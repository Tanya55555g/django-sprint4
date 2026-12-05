from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.views.generic import CreateView
from django.urls import reverse_lazy
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import PostForm, CommentForm
from .models import Category, Post, Comment
from django.views.generic import UpdateView
from django.urls import reverse
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.views.generic import DeleteView
from django.contrib.auth.forms import UserChangeForm
from django.db.models import Count


def index(request):
    post_list = Post.objects.filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    ).annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')

    paginator = Paginator(post_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'blog/index.html', {'page_obj': page_obj})


def post_detail(request, id):
    post = get_object_or_404(Post, id=id)

    # Проверка для отложенных и снятых с публикации
    if not post.is_published or post.pub_date > timezone.now(
    ) or not post.category.is_published:
        if request.user != post.author:
            raise Http404

    comments = post.comments.all()  # Сортировка уже задана в Meta модели
    form = CommentForm()

    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': comments,
        'form': form,
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )

    post_list = Post.objects.filter(
        category=category,
        is_published=True,
        pub_date__lte=timezone.now(),
    ).annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')

    # Добавляем пагинацию
    paginator = Paginator(post_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': page_obj,  # Передаем page_obj вместо post_list
    })


class RegistrationView(CreateView):
    form_class = UserCreationForm
    template_name = 'registration/registration_form.html'
    # После регистрации перекидываем на вход
    success_url = reverse_lazy('login')


User = get_user_model()


def profile(request, username):
    user = get_object_or_404(User, username=username)

    if request.user == user:
        # Для автора показываем ВСЕ посты
        post_list = user.posts.all().order_by('-pub_date')
    else:
        # Для остальных — только опубликованные и не в будущем
        post_list = user.posts.filter(
            is_published=True,
            pub_date__lte=timezone.now(),
            category__is_published=True,
        ).annotate(
            comment_count=Count('comments')
        ).order_by('-pub_date')

    # Пагинация
    paginator = Paginator(post_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'profile': user,
        'page_obj': page_obj,
    }
    return render(request, 'blog/profile.html', context)


class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        # Привязываем пост к текущему пользователю перед сохранением
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        # После сохранения перенаправляем на профиль автора
        return reverse_lazy('blog:profile', kwargs={
                            'username': self.request.user.username})


class PostUpdateView(LoginRequiredMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'
    
    def dispatch(self, request, *args, **kwargs):
        # Получаем пост, который хотят отредактировать
        self.object = self.get_object()
        # Если текущий пользователь не автор поста — перенаправляем на страницу
        # просмотра
        if self.object.author != request.user:
            return redirect('blog:post_detail', id=self.object.id)
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        # После редактирования возвращаем на страницу этого поста
        return reverse('blog:post_detail', kwargs={'id': self.object.id})


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    form = CommentForm(request.POST or None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        return redirect('blog:post_detail', id=post.id)
    return redirect('blog:post_detail', id=post.id)


@login_required
def edit_comment(request, post_id, comment_id):
    post = get_object_or_404(Post, id=post_id)
    comment = get_object_or_404(Comment, id=comment_id, post=post)

    if request.user != comment.author:
        return redirect('blog:post_detail', id=post.id)

    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post.id)

    return render(request, 'blog/comment.html', {
        'form': form,
        'post': post,
        'comment': comment
    })


class PostDeleteView(LoginRequiredMixin, DeleteView):
    model = Post
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'
    success_url = reverse_lazy('blog:index')

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.author != request.user:
            return redirect('blog:post_detail', id=self.object.id)
        return super().dispatch(request, *args, **kwargs)


@login_required
def delete_comment(request, post_id, comment_id):
    post = get_object_or_404(Post, id=post_id)
    comment = get_object_or_404(Comment, id=comment_id, post=post)

    if request.user != comment.author:
        return redirect('blog:post_detail', id=post.id)

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', id=post.id)

    return render(request, 'blog/comment.html', {
        'post': post,
        'comment': comment,
    })


User = get_user_model()


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserChangeForm
    template_name = 'blog/user.html'

    def get_object(self, queryset=None):
        # Редактируем только текущего пользователя
        return self.request.user

    def get_success_url(self):
        return reverse_lazy('blog:profile', kwargs={
                            'username': self.request.user.username})
