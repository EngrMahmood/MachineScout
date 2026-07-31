from django.urls import path

from . import views

app_name = 'scout'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),

    path('websites/', views.WebsiteListView.as_view(), name='website_list'),
    path('websites/new/', views.WebsiteCreateView.as_view(), name='website_create'),
    path('websites/<int:pk>/edit/', views.WebsiteUpdateView.as_view(), name='website_edit'),
    path('websites/<int:pk>/delete/', views.WebsiteDeleteView.as_view(), name='website_delete'),
    path('websites/<int:pk>/test/', views.website_test_selectors, name='website_test'),

    path('searches/', views.SavedSearchListView.as_view(), name='savedsearch_list'),
    path('searches/new/', views.SavedSearchCreateView.as_view(), name='savedsearch_create'),
    path('searches/<int:pk>/edit/', views.SavedSearchUpdateView.as_view(), name='savedsearch_edit'),
    path('searches/<int:pk>/delete/', views.SavedSearchDeleteView.as_view(), name='savedsearch_delete'),
    path('searches/<int:pk>/run/', views.savedsearch_run_now, name='savedsearch_run'),
]
