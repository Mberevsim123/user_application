from datetime import datetime

from sqlalchemy.dialects import postgresql

from app.models.blog_model import BlogPost
from app.models.project_model import Project
from app.models.tag_model import Tag
from app.services.tag_service import TagService


def add_tag(session, name):
    tag = Tag(name=name, slug=name.lower().replace(" ", "-"))
    session.add(tag)
    return tag


def add_project(session, slug, *tags):
    project = Project(
        title=f"Project {slug}",
        slug=slug,
        summary="A test project",
        description="A test project description",
        status="published",
    )
    for tag in tags:
        project.tags.append(tag)
    session.add(project)
    return project


def add_blog_post(session, slug, *tags):
    post = BlogPost(
        title=f"Post {slug}",
        slug=slug,
        excerpt="A test blog post",
        content="A test blog post body",
        status="published",
        published_at=datetime.utcnow(),
    )
    for tag in tags:
        post.tags.append(tag)
    session.add(post)
    return post


def test_get_popular_tags_combines_project_and_blog_usage(session):
    project_only = add_tag(session, "Project Only")
    blog_only = add_tag(session, "Blog Only")
    both = add_tag(session, "Both")
    unused = add_tag(session, "Unused")

    add_project(session, "project-1", project_only, both)
    add_project(session, "project-2", both)
    add_project(session, "project-3", project_only)
    add_blog_post(session, "post-1", blog_only, both)
    add_blog_post(session, "post-2", both)
    session.add(unused)
    session.commit()

    results = TagService.get_popular_tags(session, limit=10)

    assert [tag["name"] for tag in results] == ["Both", "Project Only", "Blog Only"]
    assert {tag["name"]: tag["usage"] for tag in results} == {
        "Both": 4,
        "Project Only": 2,
        "Blog Only": 1,
    }
    assert "Unused" not in {tag["name"] for tag in results}
    assert len({tag["id"] for tag in results}) == len(results)


def test_get_popular_tags_respects_limit(session):
    first = add_tag(session, "First")
    second = add_tag(session, "Second")
    third = add_tag(session, "Third")

    add_project(session, "project-1", first)
    add_project(session, "project-2", first)
    add_project(session, "project-3", second)
    add_blog_post(session, "post-1", third)
    session.commit()

    results = TagService.get_popular_tags(session, limit=2)

    assert len(results) == 2
    assert [tag["name"] for tag in results] == ["First", "Second"]


def test_popular_tags_query_is_postgresql_grouping_safe(session):
    query = TagService._tag_usage_query(session).order_by(Tag.name)
    compiled_sql = str(
        query.statement.compile(
            dialect=postgresql.dialect(),
            compile_kwargs={"literal_binds": True},
        )
    )

    assert "GROUP BY tags.id" not in compiled_sql
    assert "GROUP BY project_tags.tag_id" in compiled_sql
    assert "GROUP BY blog_tags.tag_id" in compiled_sql


def test_blog_route_returns_ok_when_tags_exist(client, session):
    tag = add_tag(session, "Flask")
    add_blog_post(session, "flask-post", tag)
    session.commit()

    response = client.get("/blog")

    assert response.status_code == 200
