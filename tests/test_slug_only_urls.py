from types import SimpleNamespace

from render_engine import BasePageParser, Site

from render_engine_pg.page import PGPage


def make_site(tmp_path, *, slug_only_urls=True):
    templates = tmp_path / "templates"
    templates.mkdir()
    (templates / "page.html").write_text("{{ content }}")
    return Site(
        output_path=tmp_path / "output",
        template_path=templates,
        slug_only_urls=slug_only_urls,
    )


def make_collection_page(site, *, slug="post-quantum-video", route="microblog"):
    page = PGPage(
        content="Hello",
        Parser=BasePageParser,
        slug=slug,
    )
    page.routes = [route]
    page.template = "page.html"
    page.site = site
    page._pg_collection_page = True
    page._pg_collection = SimpleNamespace(slug_only_url=None, site=site)
    return page


def test_collection_page_uses_site_slug_only_urls(tmp_path):
    site = make_site(tmp_path, slug_only_urls=True)
    page = make_collection_page(site)

    page.render(site.theme_manager)

    output = tmp_path / "output" / "microblog"
    assert (output / "post-quantum-video" / "index.html").exists()
    assert (output / "post-quantum-video.html").exists()
    assert page.url_for() == "/microblog/post-quantum-video"


def test_collection_page_respects_explicit_false(tmp_path):
    site = make_site(tmp_path, slug_only_urls=True)
    page = make_collection_page(site)
    page._pg_collection = SimpleNamespace(slug_only_url=False, site=site)

    page.render(site.theme_manager)

    output = tmp_path / "output" / "microblog"
    assert (output / "post-quantum-video.html").exists()
    assert not (output / "post-quantum-video" / "index.html").exists()
    assert page.url_for() == "/microblog/post-quantum-video.html"


def test_page_slug_only_url_overrides_site_default(tmp_path):
    site = make_site(tmp_path, slug_only_urls=False)
    page = make_collection_page(site)
    page.slug_only_url = True

    page.render(site.theme_manager)

    output = tmp_path / "output" / "microblog"
    assert (output / "post-quantum-video" / "index.html").exists()
    assert page.url_for() == "/microblog/post-quantum-video"


def test_standalone_page_uses_render_engine_native_slug_only_url(tmp_path):
    site = make_site(tmp_path, slug_only_urls=True)

    @site.page
    class About(PGPage):
        template = "page.html"
        content = "About"
        Parser = BasePageParser

    site.render()

    output = tmp_path / "output"
    assert (output / "about.html").exists()
    assert (output / "about" / "index.html").exists()
    assert site.route_list["about"].url_for() == "/about"
