from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import SavedSearchForm, TestSelectorsForm, WebsiteForm
from .matching import run_saved_search
from .models import Listing, SavedSearch, Website
from .scheduler import sync_jobs
from .scraping import scrape_website


def dashboard(request):
    saved_searches = SavedSearch.objects.all().prefetch_related('websites')
    search_id = request.GET.get('search')
    show = request.GET.get('show', 'new')

    listings = Listing.objects.select_related('saved_search', 'website')
    if search_id:
        listings = listings.filter(saved_search_id=search_id)
    if show == 'new':
        listings = listings.filter(notified=True, is_active=True)
    elif show == 'active':
        listings = listings.filter(is_active=True)
    # show == 'all' -> no extra filter

    return render(request, 'scout/dashboard.html', {
        'saved_searches': saved_searches,
        'listings': listings[:200],
        'selected_search': search_id,
        'show': show,
    })


class WebsiteListView(ListView):
    model = Website
    template_name = 'scout/website_list.html'
    context_object_name = 'websites'


class WebsiteCreateView(CreateView):
    model = Website
    form_class = WebsiteForm
    template_name = 'scout/website_form.html'
    success_url = reverse_lazy('scout:website_list')


class WebsiteUpdateView(UpdateView):
    model = Website
    form_class = WebsiteForm
    template_name = 'scout/website_form.html'
    success_url = reverse_lazy('scout:website_list')


class WebsiteDeleteView(DeleteView):
    model = Website
    template_name = 'scout/confirm_delete.html'
    success_url = reverse_lazy('scout:website_list')


def website_test_selectors(request, pk):
    website = get_object_or_404(Website, pk=pk)
    results = None
    error = None
    keywords = ''
    if request.method == 'POST':
        form = TestSelectorsForm(request.POST)
        if form.is_valid():
            keywords = form.cleaned_data['keywords']
            kw_list = [k.strip() for k in keywords.split(',') if k.strip()]
            try:
                results = scrape_website(website, kw_list)
            except Exception as exc:
                error = str(exc)
    else:
        form = TestSelectorsForm()

    return render(request, 'scout/website_test.html', {
        'website': website,
        'form': form,
        'results': results,
        'error': error,
    })


class SavedSearchListView(ListView):
    model = SavedSearch
    template_name = 'scout/savedsearch_list.html'
    context_object_name = 'saved_searches'


class SavedSearchCreateView(CreateView):
    model = SavedSearch
    form_class = SavedSearchForm
    template_name = 'scout/savedsearch_form.html'
    success_url = reverse_lazy('scout:savedsearch_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        sync_jobs()
        return response


class SavedSearchUpdateView(UpdateView):
    model = SavedSearch
    form_class = SavedSearchForm
    template_name = 'scout/savedsearch_form.html'
    success_url = reverse_lazy('scout:savedsearch_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        sync_jobs()
        return response


class SavedSearchDeleteView(DeleteView):
    model = SavedSearch
    template_name = 'scout/confirm_delete.html'
    success_url = reverse_lazy('scout:savedsearch_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        sync_jobs()
        return response


def savedsearch_run_now(request, pk):
    saved_search = get_object_or_404(SavedSearch, pk=pk)
    summary = run_saved_search(saved_search)
    if summary['errors']:
        messages.warning(
            request,
            f"Ran \"{saved_search.name}\": {summary['new_count']} new match(es). "
            f"Some websites failed: {'; '.join(summary['errors'])}",
        )
    else:
        messages.success(
            request, f"Ran \"{saved_search.name}\": {summary['new_count']} new match(es)."
        )
    return redirect('scout:savedsearch_list')
