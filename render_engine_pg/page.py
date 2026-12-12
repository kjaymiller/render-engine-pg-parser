from render_engine import RedirectPage
from render_engine.page import Page
from render_engine.themes import ThemeManager


class PGPage(Page):
    """CUSTOM PAGE OBJECT THAT MAKES IT EASY TO WORK WITH **KWARGS"""

    # ``slug_only_url`` was added to render-engine's BaseObject after this
    # package was originally released.  Declaring it here keeps PGPage usable
    # with both old and new render-engine versions.
    slug_only_url: bool | None = None

    def __init__(self, *args, **kwargs):
        # Extract Page-specific arguments for super().__init__()
        content_path = kwargs.pop("content_path", None)
        content = kwargs.pop("content", None)
        Parser = kwargs.pop("Parser", None)

        # Initialize parent Page class with required arguments
        # Page.__init__ expects: content_path, content, Parser
        super().__init__(content_path=content_path, content=content, Parser=Parser)

        # Attach remaining kwargs as attributes
        for key, value in kwargs.items():
            setattr(self, key, value)

    def _use_slug_only_url(self) -> bool:
        """Resolve the slug-only setting for this page.

        Explicit page values win, followed by the collection value, and finally
        the site-wide ``slug_only_urls`` default.
        """
        value = getattr(self, "slug_only_url", None)
        if isinstance(value, bool):
            return value

        collection = getattr(self, "_pg_collection", None)
        if collection is not None:
            value = getattr(collection, "slug_only_url", None)
            if isinstance(value, bool):
                return value
            site = getattr(collection, "site", None)
        else:
            site = getattr(self, "site", None)

        value = getattr(site, "slug_only_urls", False)
        return value if isinstance(value, bool) else False

    def _clean_url(self) -> str:
        """Return the extensionless URL for this page."""
        route = str(self.routes[0]) if self.routes else "./"
        if route in (".", "./"):
            return f"/{self._slug}"
        if route == f"./{self._slug}":
            # render-engine's Site.handle_slug_only_url() has already moved a
            # standalone page to /<slug>/index.html.
            return f"/{self._slug}"
        if route.startswith("./"):
            route = route[2:]
        route = route.strip("/")
        return f"/{route}/{self._slug}" if route else f"/{self._slug}"

    def _apply_slug_only_url(self, theme_manager: ThemeManager) -> None:
        """Render a collection page at ``<route>/<slug>/index.html``.

        Native ``slug_only_urls`` handling is performed by ``Site`` for
        standalone pages.  Pages created by ``PostgresContentManager`` are
        rendered by their collection instead, so they need the equivalent
        treatment here.  The original ``.html`` path is kept as a redirect.
        """
        route = str(self.routes[0]) if self.routes else "./"

        redirector = RedirectPage(
            redirect_url=self._clean_url(),
            path_name=self.path_name,
        )
        redirector.routes = [route]
        redirector.site = self.site
        redirector.render(theme_manager)

        # A path of ``<slug>/index.html`` lets static hosts serve the page at
        # both ``/<route>/<slug>`` and ``/<route>/<slug>/``.
        self.extension = "/index.html"
        self._slug_only_url_applied = True

    def url_for(self) -> str:
        if self._use_slug_only_url():
            return self._clean_url()
        return str(super().url_for())

    def render(self, theme_manager: ThemeManager) -> int:
        if (
            getattr(self, "_pg_collection_page", False)
            and not getattr(self, "_slug_only_url_applied", False)
            and self._use_slug_only_url()
        ):
            self._apply_slug_only_url(theme_manager)

        result = super().render(theme_manager=theme_manager)
        return result if isinstance(result, int) else 0
