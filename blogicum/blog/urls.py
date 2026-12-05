from django.urls import path
from . import views

app_name = "blog"

urlpatterns = [
    path("", views.index, name="index"),
    path("posts/<int:id>/", views.post_detail, name="post_detail"),
    path(
        "category/<slug:category_slug>/",
        views.category_posts,
        name="category_posts"),
    path(
        "profile/edit/",
        views.ProfileUpdateView.as_view(),
        name="edit_profile"),
    path("profile/<str:username>/", views.profile, name="profile"),

    # Создание поста
    path("posts/create/", views.PostCreateView.as_view(), name="create_post"),

    # Редактирование поста (БЫЛО post_edit, СТАЛО edit_post)
    path(
        "posts/<int:post_id>/edit/",
        views.PostUpdateView.as_view(),
        name="edit_post"),

    # Удаление поста (БЫЛО post_delete, СТАЛО delete_post)
    path(
        "posts/<int:post_id>/delete/",
        views.PostDeleteView.as_view(),
        name="delete_post"),

    # Комментарии
    path(
        "posts/<int:post_id>/comment/",
        views.add_comment,
        name="add_comment"),
    path("posts/<int:post_id>/edit_comment/<int:comment_id>/",
         views.edit_comment, name="edit_comment"),
    path("posts/<int:post_id>/delete_comment/<int:comment_id>/",
         views.delete_comment, name="delete_comment"),
]
