"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.apps import apps
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.jobs.views import JobListView

urlpatterns = [
    path("", JobListView.as_view(), name="home"),  # the home page is the job list (#18)
    path("accounts/", include("apps.accounts.urls")),
    path("jobs/", include("apps.jobs.urls")),
    path("applications/", include("apps.reviews.urls")),  # the review page (#38)
    path("chat/", include("apps.chat.urls")),  # #35
    path("admin/", admin.site.urls),
]

# Uploaded photos from media/ on the dev server (#64). static() returns nothing when DEBUG
# is off, so production never serves them from here: they come from Supabase Storage.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Django Debug Toolbar's /__debug__/ URLs (#135), only where local.py installed it: the
# package does not exist on Render, so importing it there would stop the server.
if apps.is_installed("debug_toolbar"):
    from debug_toolbar.toolbar import debug_toolbar_urls

    urlpatterns += debug_toolbar_urls()
