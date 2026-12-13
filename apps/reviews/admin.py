"""Admin pages for reviews: a moderator hides one that breaks the rules (#45, D30)."""

from typing import override

from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """The review list with two actions; a review's page is read-only.

    A review is never written, changed or deleted here (reviews.md D6, moderation.md
    D30): the row stays, so its author cannot rate the same work again.
    """

    list_display = ("__str__", "author", "rating", "created_at", "removed_at")
    list_filter = ("rating", "removed_at")
    actions = ("remove", "restore")

    @admin.action(description=_("Remove from the site"))
    def remove(self, request, queryset):
        """Hide the chosen reviews."""
        queryset.remove()

    @admin.action(description=_("Bring back"))
    def restore(self, request, queryset):
        """Show the chosen reviews again."""
        queryset.restore()

    @override
    def has_add_permission(self, request):
        """Only the two sides of a done job write reviews."""
        return False

    @override
    def has_change_permission(self, request, obj=None):
        """Stars and tags stay as their author gave them."""
        return False

    @override
    def has_delete_permission(self, request, obj=None):
        """Removing hides; the row stays."""
        return False
