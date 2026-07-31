from django.contrib import admin

from .models import Listing, SavedSearch, Website

admin.site.register(Website)
admin.site.register(SavedSearch)
admin.site.register(Listing)
