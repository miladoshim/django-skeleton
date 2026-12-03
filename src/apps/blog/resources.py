from import_export.resources import Resource as ImportExportResource, ModelResource
from .models import Post, Category


class PostResource(ImportExportResource):
    class Meta:
        model = Post
        fields = ["id", "title", "slug", "author__username", "created_at"]


class CategoryResource(ModelResource):
    class Meta:
        model = Category
        name = "استخراج دسته بندی ها"