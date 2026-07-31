import logging
import re

from django.core.mail import send_mail
from django.utils import timezone

from .models import Listing
from .scraping import scrape_website

logger = logging.getLogger(__name__)


def listing_matches(item, saved_search):
    title = item["title"].lower()
    if any(kw not in title for kw in saved_search.keyword_list()):
        return False
    if any(kw in title for kw in saved_search.exclude_keyword_list()):
        return False

    if saved_search.min_price is not None or saved_search.max_price is not None:
        price_value = _parse_price(item.get("price", ""))
        if price_value is None:
            # Can't verify price against the filter; be conservative and skip it
            # rather than silently including an unverifiable match.
            return False
        if saved_search.min_price is not None and price_value < saved_search.min_price:
            return False
        if saved_search.max_price is not None and price_value > saved_search.max_price:
            return False

    return True


def _parse_price(raw):
    digits = re.sub(r"[^\d.]", "", raw or "")
    if not digits:
        return None
    try:
        return float(digits)
    except ValueError:
        return None


def run_saved_search(saved_search):
    """
    Scrape every website attached to this saved search, match results against
    its criteria, dedup/refresh Listing rows, and email a digest of newly
    found matches. Returns a summary dict for logging/manual-run feedback.
    """
    new_listings = []
    errors = []

    for website in saved_search.websites.filter(is_active=True):
        seen_urls_this_pass = set()
        try:
            items = scrape_website(website, saved_search.keyword_list())
        except Exception as exc:  # network/parsing errors shouldn't kill other websites
            logger.warning("Scrape failed for %s (%s): %s", website.name, saved_search.name, exc)
            errors.append(f"{website.name}: {exc}")
            continue

        for item in items:
            if not listing_matches(item, saved_search):
                continue
            seen_urls_this_pass.add(item["url"])

            listing, created = Listing.objects.get_or_create(
                saved_search=saved_search,
                url=item["url"],
                defaults={
                    "website": website,
                    "title": item["title"],
                    "price": item.get("price", ""),
                    "image_url": item.get("image_url", ""),
                    "location": item.get("location", ""),
                },
            )
            if created:
                new_listings.append(listing)
            else:
                if not listing.is_active:
                    listing.is_active = True
                listing.save(update_fields=["is_active", "last_seen"])

        # Anything previously active for this website+search that wasn't seen
        # in this pass has dropped off the source site ("old ads removed").
        Listing.objects.filter(
            saved_search=saved_search, website=website, is_active=True
        ).exclude(url__in=seen_urls_this_pass).update(is_active=False)

    saved_search.last_run_at = timezone.now()
    saved_search.save(update_fields=["last_run_at"])

    if new_listings:
        _send_digest_email(saved_search, new_listings)
        Listing.objects.filter(id__in=[l.id for l in new_listings]).update(notified=True)

    return {
        "new_count": len(new_listings),
        "errors": errors,
    }


def _send_digest_email(saved_search, listings):
    lines = [f"New matches for saved search \"{saved_search.name}\":", ""]
    for listing in listings:
        price = f" — {listing.price}" if listing.price else ""
        location = f" ({listing.location})" if listing.location else ""
        lines.append(f"- {listing.title}{price}{location}\n  {listing.url}")
    body = "\n".join(lines)

    send_mail(
        subject=f"MachineScout: {len(listings)} new match(es) for {saved_search.name}",
        message=body,
        from_email=None,
        recipient_list=[saved_search.notification_email],
        fail_silently=True,
    )
