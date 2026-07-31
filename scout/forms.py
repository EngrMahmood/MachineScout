from django import forms

from .models import SavedSearch, Website


class WebsiteForm(forms.ModelForm):
    class Meta:
        model = Website
        fields = [
            'name', 'search_url_template', 'item_selector', 'title_selector',
            'price_selector', 'link_selector', 'image_selector', 'location_selector',
            'is_active',
        ]
        widgets = {name: forms.TextInput(attrs={'class': 'input'}) for name in fields if name != 'is_active'}


class SavedSearchForm(forms.ModelForm):
    class Meta:
        model = SavedSearch
        fields = [
            'name', 'keywords', 'exclude_keywords', 'min_price', 'max_price',
            'websites', 'interval_hours', 'notification_email', 'is_active',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'input'}),
            'keywords': forms.TextInput(attrs={'class': 'input'}),
            'exclude_keywords': forms.TextInput(attrs={'class': 'input'}),
            'min_price': forms.NumberInput(attrs={'class': 'input'}),
            'max_price': forms.NumberInput(attrs={'class': 'input'}),
            'notification_email': forms.EmailInput(attrs={'class': 'input'}),
            'websites': forms.CheckboxSelectMultiple,
        }


class TestSelectorsForm(forms.Form):
    keywords = forms.CharField(
        required=False,
        help_text="Optional keywords to plug into {query} for the test fetch.",
        widget=forms.TextInput(attrs={'class': 'input'}),
    )
