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

from apps.jobs.views import JobListView, LandingView
from config.views import sentry_check

urlpatterns = [
    # The landing page for guests; logged-in users go on to the job list (#84, D2, D3).
    path("", LandingView.as_view(), name="landing"),
    # The job list (#18). It keeps the name "home" from when it was the home page, so every
    # link and redirect to it reaches /jobs/ unchanged (#84, branding.md D24).
    path("jobs/", JobListView.as_view(), name="home"),
    path("accounts/", include("apps.accounts.urls")),
    path("jobs/", include("apps.jobs.urls")),
    path("applications/", include("apps.reviews.urls")),  # the review page (#38)
    path("chat/", include("apps.chat.urls")),  # #35
    path("admin/", admin.site.urls),
    # An error on purpose for superusers, the live check of Sentry (#73, D8); 404 for others.
    path("sentry-check/", sentry_check, name="sentry_check"),
]

# Uploaded photos from media/ on the dev server (#64). static() returns nothing when DEBUG
# is off, so production never serves them from here: they come from Supabase Storage.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Django Debug Toolbar's /__debug__/ URLs (#135), only where local.py installed it: the
# package does not exist on Render, so importing it there would stop the server.
if apps.is_installed("debug_toolbar"):
    from debug_toolbar.toolbar import debug_toolbar_urls

    urlpatterns += debug_toolbar_urls()
