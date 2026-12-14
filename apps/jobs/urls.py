"""URLs of the job pages, mounted under /jobs/ (#16, #19, #24, #26)."""

from django.urls import path

from . import views

urlpatterns = [
    path("new/", views.JobCreateView.as_view(), name="job_create"),
    path("mine/", views.MyJobsView.as_view(), name="my_jobs"),
    # The open jobs on a map, for everyone (#42).
    path("map/", views.JobMapView.as_view(), name="job_map"),
    # The job form's place search, asked by HTMX (#41).
    path("places/", views.PlaceSearchView.as_view(), name="place_search"),
    # The worker's own applications (#26).
    path(
        "applications/",
        views.MyApplicationsView.as_view(),
        name="my_applications",
    ),
    # <int:pk>: only digits reach the view; get_object() finds the job by this id.
    path("<int:pk>/", views.JobDetailView.as_view(), name="job_detail"),
    path("<int:pk>/apply/", views.JobApplyView.as_view(), name="job_apply"),
    path("<int:pk>/appeal/", views.JobAppealView.as_view(), name="job_appeal"),  # #45
    path("<int:pk>/edit/", views.JobEditView.as_view(), name="job_edit"),
    path("<int:pk>/cancel/", views.JobCancelView.as_view(), name="job_cancel"),
    path("<int:pk>/done/", views.JobDoneView.as_view(), name="job_done"),  # #37
    # Photos (#64): add to a job (pk = the job), delete one photo (pk = the photo).
    path("<int:pk>/photos/", views.JobPhotoAddView.as_view(), name="job_photo_add"),
    # Decisions on one application (#24); pk = the application.
    path(
        "applications/<int:pk>/accept/",
        views.ApplicationAcceptView.as_view(),
        name="application_accept",
    ),
    path(
        "applications/<int:pk>/reject/",
        views.ApplicationRejectView.as_view(),
        name="application_reject",
    ),
    path(
        "applications/<int:pk>/cancel/",
        views.ApplicationCancelView.as_view(),
        name="application_cancel",
    ),
    # The worker withdraws their own application (#26).
    path(
        "applications/<int:pk>/withdraw/",
        views.ApplicationWithdrawView.as_view(),
        name="application_withdraw",
    ),
    path(
        "photos/<int:pk>/delete/",
        views.JobPhotoDeleteView.as_view(),
        name="job_photo_delete",
    ),
]
