from rest_framework.pagination import PageNumberPagination


class Pagination(PageNumberPagination):
    """Every list takes page and page_size, as in contracts/_shared."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
