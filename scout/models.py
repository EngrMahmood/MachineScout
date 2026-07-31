from django.db import models


class Website(models.Model):
    name = models.CharField(max_length=200)
    search_url_template = models.CharField(
        max_length=1000,
        help_text="URL used to search this site. Include {query} where the "
        "keywords should go, e.g. https://www.machinio.com/search?q={query}",
    )
    item_selector = models.CharField(
        max_length=500,
        help_text="CSS selector matching each individual listing/result on the search page.",
    )
    title_selector = models.CharField(max_length=500, blank=True)
    price_selector = models.CharField(max_length=500, blank=True)
    link_selector = models.CharField(
        max_length=500,
        blank=True,
        help_text="CSS selector for the <a> tag inside each item. Leave blank to use the item itself if it is an <a>.",
    )
    image_selector = models.CharField(max_length=500, blank=True)
    location_selector = models.CharField(max_length=500, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class SavedSearch(models.Model):
    INTERVAL_CHOICES = [
        (1, "Every hour"),
        (6, "Every 6 hours"),
        (12, "Every 12 hours"),
        (24, "Once a day"),
        (168, "Once a week"),
    ]

    name = models.CharField(max_length=200)
    keywords = models.CharField(
        max_length=500,
        help_text="Words that must appear in a listing title, comma-separated "
        "(matched case-insensitively, all must be present). "
        "E.g. Picanol, Loom, Dobby, 340",
    )
    exclude_keywords = models.CharField(
        max_length=500,
        blank=True,
        help_text="Optional: comma-separated words that disqualify a listing if present.",
    )
    min_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    max_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    websites = models.ManyToManyField(Website, related_name="saved_searches")
    interval_hours = models.PositiveIntegerField(choices=INTERVAL_CHOICES, default=24)
    notification_email = models.EmailField()
    is_active = models.BooleanField(default=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def keyword_list(self):
        return [k.strip().lower() for k in self.keywords.split(",") if k.strip()]

    def exclude_keyword_list(self):
        return [k.strip().lower() for k in self.exclude_keywords.split(",") if k.strip()]

    def __str__(self):
        return self.name


class Listing(models.Model):
    saved_search = models.ForeignKey(SavedSearch, on_delete=models.CASCADE, related_name="listings")
    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name="listings")
    title = models.CharField(max_length=500)
    price = models.CharField(max_length=200, blank=True)
    url = models.URLField(max_length=1000)
    image_url = models.URLField(max_length=1000, blank=True)
    location = models.CharField(max_length=300, blank=True)
    is_active = models.BooleanField(default=True)
    notified = models.BooleanField(default=False)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("saved_search", "url")
        ordering = ["-first_seen"]

    def __str__(self):
        return self.title
