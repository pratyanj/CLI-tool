"""
Pre-built model templates for common domains.

Generates real, working Django models with serializers, views,
URLs, and admin configuration for common use cases:
  - user_profile: Extended user model with avatar, bio, etc.
  - product: E-commerce product catalog
  - blog: Blog posts with categories and tags
  - order: Order management with line items
  - notification: In-app notification system
"""

from __future__ import annotations

from pathlib import Path

from api_forge.config import ProjectConfig
from api_forge.utils.file_ops import FileTracker, create_file, create_directory, ensure_init_file
from api_forge.utils.naming import to_pascal_case


# ── Template Registry ────────────────────────────────────────────

AVAILABLE_TEMPLATES = {
    "user_profile": {
        "description": "Extended user model with profile fields",
        "app_name": "accounts",
    },
    "product": {
        "description": "E-commerce product catalog with categories",
        "app_name": "products",
    },
    "blog": {
        "description": "Blog posts with categories and tags",
        "app_name": "blog",
    },
    "order": {
        "description": "Order management with line items",
        "app_name": "orders",
    },
    "notification": {
        "description": "In-app notification system",
        "app_name": "notifications",
    },
}


class ModelTemplateGenerator:
    """Generate pre-built model templates."""

    def __init__(self, config: ProjectConfig, tracker: FileTracker, project_root: Path):
        self.config = config
        self.tracker = tracker
        self.project_root = project_root

    def generate(self, template_names: list[str]):
        """Generate the requested model templates."""
        apps_dir = self.project_root / "apps"

        for name in template_names:
            if name not in AVAILABLE_TEMPLATES:
                continue

            info = AVAILABLE_TEMPLATES[name]
            app_name = info["app_name"]
            app_dir = apps_dir / app_name

            create_directory(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
            ensure_init_file(app_dir, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

            # Generate template files
            generator_fn = getattr(self, f"_gen_{name}", None)
            if generator_fn:
                generator_fn(app_dir, app_name)

            # Always generate apps.py
            self._write_apps_config(app_dir, app_name)

    # ── User Profile ─────────────────────────────────────────────

    def _gen_user_profile(self, app_dir: Path, app_name: str):
        """Generate user profile model template."""
        # Models
        models = '''"""
User profile models.
"""
from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Extended user profile linked to Django's auth User."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    bio = models.TextField(max_length=500, blank=True, default="")
    date_of_birth = models.DateField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, default="")
    website = models.URLField(blank=True, default="")
    location = models.CharField(max_length=100, blank=True, default="")
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        return f"{self.user.username}'s Profile"

    @property
    def full_name(self):
        return f"{self.user.first_name} {self.user.last_name}".strip()
'''
        # Serializers
        serializers = '''"""
Serializers for user profiles.
"""
from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.accounts.models import UserProfile

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name"]
        read_only_fields = ["id"]


class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = UserProfile
        fields = [
            "id", "user", "full_name", "avatar", "bio",
            "date_of_birth", "phone", "website", "location",
            "is_verified", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "is_verified", "created_at", "updated_at"]


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ["bio", "date_of_birth", "phone", "website", "location", "avatar"]
'''
        # Views
        views = '''"""
Views for user profiles.
"""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserProfile
from apps.accounts.serializers import UserProfileSerializer, UserProfileUpdateSerializer


class MyProfileView(APIView):
    """Get or update the current user's profile."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile)
        return Response(serializer.data)

    def patch(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileUpdateSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserProfileSerializer(profile).data)


class HealthCheckView(APIView):
    """Health check endpoint."""
    permission_classes = []

    def get(self, request):
        return Response({"status": "healthy", "app": "accounts"})
'''
        # URLs
        urls = '''"""
URL patterns for user profiles.
"""
from django.urls import path
from apps.accounts.views import MyProfileView, HealthCheckView

app_name = "accounts"

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("me/", MyProfileView.as_view(), name="my-profile"),
]
'''
        # Admin
        admin = '''"""
Admin configuration for user profiles.
"""
from django.contrib import admin
from apps.accounts.models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "is_verified", "location", "created_at"]
    list_filter = ["is_verified", "created_at"]
    search_fields = ["user__username", "user__email", "bio", "location"]
    readonly_fields = ["created_at", "updated_at"]
'''
        # Tests
        tests = '''"""
Tests for user profiles.
"""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

User = get_user_model()


class UserProfileTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpass123")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_get_profile(self):
        response = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_profile(self):
        response = self.client.patch("/api/v1/accounts/me/", {"bio": "Hello world"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["bio"], "Hello world")
'''
        for filename, content in [
            ("models.py", models), ("serializers.py", serializers),
            ("views.py", views), ("urls.py", urls),
            ("admin.py", admin), ("tests.py", tests),
        ]:
            create_file(app_dir / filename, content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    # ── Product ──────────────────────────────────────────────────

    def _gen_product(self, app_dir: Path, app_name: str):
        """Generate product catalog model template."""
        models = '''"""
Product catalog models.
"""
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    """Product category with hierarchical support."""

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True, default="")
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE,
        null=True, blank=True, related_name="children",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(models.Model):
    """Product model for e-commerce."""

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True)
    description = models.TextField(blank=True, default="")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    compare_at_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Original price before discount",
    )
    sku = models.CharField(max_length=50, unique=True, blank=True, null=True)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="products",
    )
    stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def is_on_sale(self):
        return self.compare_at_price and self.compare_at_price > self.price

    @property
    def in_stock(self):
        return self.stock > 0

    @property
    def discount_percentage(self):
        if self.is_on_sale:
            return round((1 - self.price / self.compare_at_price) * 100)
        return 0
'''
        serializers = '''"""
Serializers for products.
"""
from rest_framework import serializers
from apps.products.models import Category, Product


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "description", "parent", "is_active"]


class ProductListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    is_on_sale = serializers.ReadOnlyField()
    in_stock = serializers.ReadOnlyField()
    discount_percentage = serializers.ReadOnlyField()

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "price", "compare_at_price",
            "category", "is_on_sale", "in_stock", "discount_percentage",
            "is_featured", "image", "created_at",
        ]


class ProductDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category", write_only=True, required=False,
    )

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "description", "price", "compare_at_price",
            "sku", "category", "category_id", "stock", "is_active",
            "is_featured", "image", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]
'''
        views = '''"""
Views for the products app.
"""
from rest_framework import status
from rest_framework.generics import ListAPIView, RetrieveAPIView, ListCreateAPIView
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.products.models import Category, Product
from apps.products.serializers import (
    CategorySerializer, ProductListSerializer, ProductDetailSerializer,
)


class CategoryListView(ListAPIView):
    """List all active categories."""
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class ProductListView(ListAPIView):
    """List active products with filtering."""
    serializer_class = ProductListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = Product.objects.filter(is_active=True).select_related("category")
        category = self.request.query_params.get("category")
        featured = self.request.query_params.get("featured")
        if category:
            qs = qs.filter(category__slug=category)
        if featured:
            qs = qs.filter(is_featured=True)
        return qs


class ProductDetailView(RetrieveAPIView):
    """Get a single product by slug."""
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductDetailSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"


class HealthCheckView(APIView):
    permission_classes = []
    def get(self, request):
        return Response({"status": "healthy", "app": "products"})
'''
        urls = '''"""
URL patterns for the products app.
"""
from django.urls import path
from apps.products.views import (
    CategoryListView, ProductListView, ProductDetailView, HealthCheckView,
)

app_name = "products"

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("", ProductListView.as_view(), name="product-list"),
    path("<slug:slug>/", ProductDetailView.as_view(), name="product-detail"),
]
'''
        admin = '''"""
Admin configuration for products.
"""
from django.contrib import admin
from apps.products.models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "parent", "is_active", "created_at"]
    list_filter = ["is_active"]
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ["name"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "price", "stock", "category", "is_active", "is_featured"]
    list_filter = ["is_active", "is_featured", "category"]
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ["name", "sku", "description"]
    readonly_fields = ["created_at", "updated_at"]
'''
        tests = '''"""
Tests for the products app.
"""
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from apps.products.models import Category, Product


class ProductTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.category = Category.objects.create(name="Electronics", slug="electronics")
        self.product = Product.objects.create(
            name="Laptop", slug="laptop", price=999.99,
            category=self.category, stock=10,
        )

    def test_list_products(self):
        response = self.client.get("/api/v1/products/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_product_detail(self):
        response = self.client.get("/api/v1/products/laptop/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Laptop")

    def test_list_categories(self):
        response = self.client.get("/api/v1/products/categories/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
'''
        for filename, content in [
            ("models.py", models), ("serializers.py", serializers),
            ("views.py", views), ("urls.py", urls),
            ("admin.py", admin), ("tests.py", tests),
        ]:
            create_file(app_dir / filename, content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    # ── Blog ─────────────────────────────────────────────────────

    def _gen_blog(self, app_dir: Path, app_name: str):
        """Generate blog model template."""
        models = '''"""
Blog models.
"""
from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Tag(models.Model):
    """Blog post tag."""
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=60, unique=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Post(models.Model):
    """Blog post model."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True)
    excerpt = models.TextField(max_length=500, blank=True, default="")
    content = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts",
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="posts")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    featured_image = models.ImageField(upload_to="blog/", blank=True, null=True)
    published_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED
'''
        serializers = '''"""
Serializers for blog.
"""
from rest_framework import serializers
from apps.blog.models import Tag, Post


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "slug"]


class PostListSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.username", read_only=True)
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        fields = ["id", "title", "slug", "excerpt", "author_name", "tags", "status", "published_at"]


class PostDetailSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.username", read_only=True)
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        fields = [
            "id", "title", "slug", "excerpt", "content", "author_name",
            "tags", "status", "featured_image", "published_at", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]
'''
        views = '''"""
Views for the blog app.
"""
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.blog.models import Post
from apps.blog.serializers import PostListSerializer, PostDetailSerializer


class PostListView(ListAPIView):
    serializer_class = PostListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Post.objects.filter(status="published").select_related("author").prefetch_related("tags")


class PostDetailView(RetrieveAPIView):
    queryset = Post.objects.filter(status="published")
    serializer_class = PostDetailSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"


class HealthCheckView(APIView):
    permission_classes = []
    def get(self, request):
        return Response({"status": "healthy", "app": "blog"})
'''
        urls = '''"""URL patterns for the blog app."""
from django.urls import path
from apps.blog.views import PostListView, PostDetailView, HealthCheckView

app_name = "blog"

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("posts/", PostListView.as_view(), name="post-list"),
    path("posts/<slug:slug>/", PostDetailView.as_view(), name="post-detail"),
]
'''
        admin = '''"""Admin for blog."""
from django.contrib import admin
from apps.blog.models import Tag, Post


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["title", "author", "status", "published_at", "created_at"]
    list_filter = ["status", "created_at", "tags"]
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ["title", "content"]
    raw_id_fields = ["author"]
    date_hierarchy = "published_at"
'''
        tests = '''"""Tests for the blog app."""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status as http_status
from apps.blog.models import Post

User = get_user_model()


class BlogTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="blogger", password="pass123")
        self.post = Post.objects.create(
            title="Test Post", slug="test-post",
            content="Hello world", author=self.user, status="published",
        )

    def test_list_posts(self):
        response = self.client.get("/api/v1/blog/posts/")
        self.assertEqual(response.status_code, http_status.HTTP_200_OK)

    def test_post_detail(self):
        response = self.client.get("/api/v1/blog/posts/test-post/")
        self.assertEqual(response.status_code, http_status.HTTP_200_OK)
'''
        for filename, content in [
            ("models.py", models), ("serializers.py", serializers),
            ("views.py", views), ("urls.py", urls),
            ("admin.py", admin), ("tests.py", tests),
        ]:
            create_file(app_dir / filename, content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    # ── Notification ─────────────────────────────────────────────

    def _gen_notification(self, app_dir: Path, app_name: str):
        """Generate notification model template."""
        models = '''"""
Notification models.
"""
from django.conf import settings
from django.db import models


class Notification(models.Model):
    """In-app notification model."""

    class NotificationType(models.TextChoices):
        INFO = "info", "Info"
        SUCCESS = "success", "Success"
        WARNING = "warning", "Warning"
        ERROR = "error", "Error"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications",
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=10, choices=NotificationType.choices, default=NotificationType.INFO,
    )
    is_read = models.BooleanField(default=False)
    action_url = models.URLField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.notification_type}] {self.title}"

    def mark_as_read(self):
        from django.utils import timezone
        self.is_read = True
        self.read_at = timezone.now()
        self.save(update_fields=["is_read", "read_at"])
'''
        serializers = '''"""Serializers for notifications."""
from rest_framework import serializers
from apps.notifications.models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "notification_type", "is_read", "action_url", "created_at", "read_at"]
        read_only_fields = ["id", "created_at", "read_at"]
'''
        views = '''"""Views for notifications."""
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import Notification
from apps.notifications.serializers import NotificationSerializer


class NotificationListView(ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)


class UnreadCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return Response({"unread_count": count})


class MarkAllReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        updated = Notification.objects.filter(
            recipient=request.user, is_read=False,
        ).update(is_read=True)
        return Response({"marked_read": updated})


class MarkReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            notification = Notification.objects.get(pk=pk, recipient=request.user)
            notification.mark_as_read()
            return Response(NotificationSerializer(notification).data)
        except Notification.DoesNotExist:
            return Response({"error": "Not found"}, status=status.HTTP_404_NOT_FOUND)


class HealthCheckView(APIView):
    permission_classes = []
    def get(self, request):
        return Response({"status": "healthy", "app": "notifications"})
'''
        urls = '''"""URL patterns for notifications."""
from django.urls import path
from apps.notifications.views import (
    NotificationListView, UnreadCountView, MarkAllReadView, MarkReadView, HealthCheckView,
)

app_name = "notifications"

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("", NotificationListView.as_view(), name="notification-list"),
    path("unread-count/", UnreadCountView.as_view(), name="unread-count"),
    path("mark-all-read/", MarkAllReadView.as_view(), name="mark-all-read"),
    path("<int:pk>/read/", MarkReadView.as_view(), name="mark-read"),
]
'''
        admin = '''"""Admin for notifications."""
from django.contrib import admin
from apps.notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "recipient", "notification_type", "is_read", "created_at"]
    list_filter = ["notification_type", "is_read", "created_at"]
    search_fields = ["title", "message"]
    readonly_fields = ["created_at", "read_at"]
'''
        tests = '''"""Tests for notifications."""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status as http_status
from apps.notifications.models import Notification

User = get_user_model()


class NotificationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass123")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.notification = Notification.objects.create(
            recipient=self.user, title="Test", message="Hello",
        )

    def test_list_notifications(self):
        response = self.client.get("/api/v1/notifications/")
        self.assertEqual(response.status_code, http_status.HTTP_200_OK)

    def test_unread_count(self):
        response = self.client.get("/api/v1/notifications/unread-count/")
        self.assertEqual(response.status_code, http_status.HTTP_200_OK)
        self.assertEqual(response.data["unread_count"], 1)

    def test_mark_read(self):
        response = self.client.post(f"/api/v1/notifications/{self.notification.pk}/read/")
        self.assertEqual(response.status_code, http_status.HTTP_200_OK)
'''
        for filename, content in [
            ("models.py", models), ("serializers.py", serializers),
            ("views.py", views), ("urls.py", urls),
            ("admin.py", admin), ("tests.py", tests),
        ]:
            create_file(app_dir / filename, content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    # ── Order ────────────────────────────────────────────────────

    def _gen_order(self, app_dir: Path, app_name: str):
        """Generate order model template (simplified)."""
        models = '''"""
Order models.
"""
from django.conf import settings
from django.db import models
import uuid


class Order(models.Model):
    """Customer order model."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"
        REFUNDED = "refunded", "Refunded"

    order_number = models.CharField(max_length=32, unique=True, editable=False)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders",
    )
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    notes = models.TextField(blank=True, default="")
    shipping_address = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.order_number}"

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = uuid.uuid4().hex[:12].upper()
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    """Line item within an order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product_name = models.CharField(max_length=255)
    product_sku = models.CharField(max_length=50, blank=True, default="")
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity}x {self.product_name}"

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)
'''
        serializers = '''"""Serializers for orders."""
from rest_framework import serializers
from apps.orders.models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["id", "product_name", "product_sku", "quantity", "unit_price", "total_price"]
        read_only_fields = ["id", "total_price"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source="customer.username", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id", "order_number", "customer_name", "status",
            "subtotal", "tax", "total", "notes", "shipping_address",
            "items", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "order_number", "created_at", "updated_at"]
'''
        views = '''"""Views for orders."""
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import Order
from apps.orders.serializers import OrderSerializer


class OrderListView(ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(customer=self.request.user).prefetch_related("items")


class OrderDetailView(RetrieveAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "order_number"

    def get_queryset(self):
        return Order.objects.filter(customer=self.request.user)


class HealthCheckView(APIView):
    permission_classes = []
    def get(self, request):
        return Response({"status": "healthy", "app": "orders"})
'''
        urls = '''"""URL patterns for orders."""
from django.urls import path
from apps.orders.views import OrderListView, OrderDetailView, HealthCheckView

app_name = "orders"

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("", OrderListView.as_view(), name="order-list"),
    path("<str:order_number>/", OrderDetailView.as_view(), name="order-detail"),
]
'''
        admin = '''"""Admin for orders."""
from django.contrib import admin
from apps.orders.models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["total_price"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["order_number", "customer", "status", "total", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["order_number", "customer__username"]
    inlines = [OrderItemInline]
    readonly_fields = ["order_number", "created_at", "updated_at"]
'''
        tests = '''"""Tests for orders."""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status as http_status
from apps.orders.models import Order

User = get_user_model()


class OrderTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="buyer", password="pass123")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.order = Order.objects.create(customer=self.user, total=99.99)

    def test_list_orders(self):
        response = self.client.get("/api/v1/orders/")
        self.assertEqual(response.status_code, http_status.HTTP_200_OK)

    def test_order_detail(self):
        response = self.client.get(f"/api/v1/orders/{self.order.order_number}/")
        self.assertEqual(response.status_code, http_status.HTTP_200_OK)
'''
        for filename, content in [
            ("models.py", models), ("serializers.py", serializers),
            ("views.py", views), ("urls.py", urls),
            ("admin.py", admin), ("tests.py", tests),
        ]:
            create_file(app_dir / filename, content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)

    # ── Helper ───────────────────────────────────────────────────

    def _write_apps_config(self, app_dir: Path, app_name: str):
        """Generate apps.py."""
        class_name = to_pascal_case(app_name)
        content = f'''from django.apps import AppConfig


class {class_name}Config(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.{app_name}"
    label = "{app_name}"
    verbose_name = "{to_pascal_case(app_name)}"
'''
        create_file(app_dir / "apps.py", content, tracker=self.tracker, dry_run=self.config.dry_run, verbose=self.config.verbose)
