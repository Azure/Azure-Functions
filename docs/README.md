# Publishing Azure Functions updates

This directory is a Jekyll blog compatible with GitHub Pages. Posts are Markdown,
reviewed through pull requests. Like the App Service team blog, the homepage lists
recent posts with dates, authors, reading times, and excerpts. Top navigation
groups articles by three reserved tags: **product**, **security**, and **engineering**.
The site also has an Atom feed at `feed.xml` and search/social metadata.

## Preview locally

Use Ruby 3.3 or later and Bundler (the workflow uses Ruby 3.3):

```sh
cd docs
bundle install
bundle exec jekyll serve --host 127.0.0.1
```

Open <http://127.0.0.1:4000/Azure-Functions/>.
For a one-time production build, run `bundle exec jekyll build --strict_front_matter`.
Generated output is in `_site/` and must not be committed.

## Write an update

1. Add a file named `_posts/YYYY-MM-DD-short-title.md`. All articles belong in
   `_posts/`; there is no drafts folder or separate draft-preview mode.
2. Use the template below. Include at least one reserved tag: `product` for
   product announcements, `security` for public security updates, or `engineering`
   for technical deep dives. Multiple reserved tags list the article in multiple
   tabs. Additional descriptive tags are allowed but do not create navigation tabs.
3. Use a current or past publication date in UTC. Future-dated posts and
   `published: false` are rejected by the build check because Jekyll hides them.
   Keep work in a pull request until it is ready to publish.
4. Preview the page, topic archive, and feed. For images, place files in
   `assets/images/` and use `{{ '/assets/images/file.png' | relative_url }}` in
   Markdown links. Use `relative_url` for internal links so the repository path
   works locally and on Pages.
5. Open a pull request and obtain the appropriate editorial/product review.
   Merge only when the announcement is approved for public release.

```markdown
---
title: "Your announcement title"
description: "A short summary for the homepage and search engines."
author: "Your name"
tags: [product]
---

Describe what changed, who is affected, and any action required.
Link to the relevant documentation or published advisory.
```

For example, `_posts/2026-11-19-java4shell-security-update.md` is published at
`/Azure-Functions/2026/11/19/java4shell-security-update/`, on the homepage, in the
Security tab, and in the RSS feed. Use lowercase tag names exactly as shown above;
`categories` does not control the tabs.

Pull requests in this public repository are **public**. Never put confidential plans,
embargoed announcements, credentials, or undisclosed vulnerabilities here.
Follow [SECURITY.md](../SECURITY.md) and coordinate security communications with
MSRC before publishing. Link to approved public advisories rather than using
the blog as a vulnerability-reporting channel.

## Request an AI-assisted draft

Code owners for `docs/_posts/` can open a public **Blog request** issue for
troubleshooting, security, or deprecation. Complete all fields with verified,
public information and source URLs. Once the request is ready, add the
`blog:ready` label. The workflow checks the **issue author's** ownership,
including active membership in a listed owner team, before assigning the issue
to Copilot. The three skills in `.github/skills/` guide the draft. Copilot opens
a draft PR linked to the issue; assignment is not a guarantee of a successful
draft. Check the Copilot session and workflow run if one does not appear.

The engineer must review all facts, links, actions, and `TODO`s and obtain the
appropriate approvals before merging. For security posts, coordinate with MSRC
and use only approved public advisories. Do not include private incident details,
secrets, embargoed announcements, or undisclosed vulnerabilities in issues or PRs.

The workflow processes only open issues with `blog:ready` and exactly one of
`blog:troubleshooting`, `blog:security`, or `blog:deprecation`. Missing fields,
unauthorized authors, inaccessible team membership, unsupported CODEOWNERS rules,
and API errors stop the workflow; see its Actions run for the reason. The
`blog:draft-requested` label reserves a request before assignment to prevent
duplicate drafts. If assignment fails, **first verify that no Copilot session or
PR was created**; only then remove `blog:draft-requested` and remove and re-add
`blog:ready` to retry. Do not remove the marker merely to update an existing draft.

### One-time repository setup

- Create the five labels `blog:ready`, `blog:draft-requested`,
  `blog:troubleshooting`, `blog:security`, and `blog:deprecation`. Issue forms
  depend on the type labels already existing.
- Enable Copilot cloud agent for this repository. Configure the repository secret
  `BLOG_AUTOMATION_TOKEN` with an organization-approved user token authorized for
  this repository and able to see the CODEOWNERS teams. For a fine-grained PAT,
  Copilot assignment requires repository read access to metadata and read/write
  access to actions, contents, issues, and pull requests; team membership checks
  require organization members read access. A classic PAT needs `repo` and
  `read:org`. Follow the organization's SSO and token approval requirements.
  See [Copilot's API authentication requirements](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/use-cloud-agent-via-the-api#using-the-issues-api).
- Protect the default branch and require code-owner reviews. This workflow gates
  automated drafts; it does not prevent other users from opening PRs by other
  means or replace publication approval.

The ownership check reads the default branch's `.github/CODEOWNERS` and supports
anchored literal file and directory patterns. It deliberately stops on wildcards,
unanchored patterns, and post-specific rules instead of guessing whether the
author owns every possible generated post. Update and test the check before
introducing such rules. The automation token and labels are repository settings,
not created by merging this PR.

For substantive edits to an existing post, add a quoted ISO 8601
`last_modified_at` timestamp and explain the correction in the article. Keep the
filename and URL stable so existing links and feed entries continue to work.

## Build and deployment

The site is published by the GitHub Actions workflow
[`.github/workflows/pages.yml`](../.github/workflows/pages.yml). In
**Settings > Pages**, **Build and deployment > Source** must be set to
**GitHub Actions**.

- Pull requests that change `docs/**` build the site and upload a preview artifact,
  without deploying.
- Merges to `main` that change `docs/**` immediately build and deploy the site.
- **Actions > Updates blog (GitHub Pages) > Run workflow** redeploys manually.

After building, the workflow runs
`bundle exec ruby ../.github/scripts/validate-blog.rb ../_site` from `docs/`.
This rejects drafts, excluded posts, and missing reserved tags, and checks that
every article appears on the homepage and exactly the topic archives it is tagged
with. Run the same command locally after building to `../_site`, or omit the
destination argument to check the default `docs/_site/` output.

The expected site URL is <https://azure.github.io/Azure-Functions/>. If a custom
domain is configured, update `url` and `baseurl` in `_config.yml` to match.

The workflow builds using the versions locked in `Gemfile.lock`, the same as
local previews. No personal access token or Azure resources are required.
Restrict the `github-pages` environment to the `main` branch under
**Settings > Environments**.

The blog, deployment workflow, and CODEOWNERS file have designated code owners.
Require code-owner reviews in branch protection to enforce approval by at least
one owner. The CODEOWNERS file applies to pull requests after it is merged to
their base branch. Security announcements still require the appropriate MSRC
coordination; code-owner approval alone does not enforce that process.
