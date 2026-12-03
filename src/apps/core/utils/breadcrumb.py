from django.urls import reverse


def make_breadcrumb(*items):
    result = []
    for title, url_name in items:
        try:
            url = reverse(url_name)
        except Exception:
            url = "#"
        result.append({"title": title, "url": url})
    return result