import importlib.util
import io
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError


path = Path(__file__).resolve().parents[1] / "request-blog-draft.py"
spec = importlib.util.spec_from_file_location("blog_request", path)
blog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(blog)


def issue(kind="troubleshooting"):
    skill, *fields = blog.TYPES[f"blog:{kind}"]
    body = "\n\n".join(f"### {name}\n\n{'https://example.com' if name == 'Public sources' else 'Confirmed information'}"
                       for name in (*blog.COMMON_FIELDS, *fields))
    if kind == "security":
        body += "\n\n### Public release\n\n- [x] This request contains only approved public information."
    return {
        "state": "open",
        "labels": [{"name": "blog:ready"}, {"name": f"blog:{kind}"}],
        "assignees": [],
        "user": {"login": "owner", "type": "User"},
        "body": body,
    }


class TeamMembershipTests(unittest.TestCase):
    def test_only_active_members_are_authorized(self):
        for state, expected in (("active", True), ("pending", False)):
            with self.subTest(state=state), patch.object(blog, "api", return_value={"state": state}) as mock:
                self.assertEqual(blog.authorized("member"), expected)
                self.assertEqual(mock.call_args_list[0].args, ("GET", blog.TEAM_PATH))
                self.assertEqual(mock.call_args_list[1].args, ("GET", f"{blog.TEAM_PATH}/memberships/member"))

    def test_inaccessible_team_is_not_treated_as_nonmembership(self):
        def inaccessible(*_):
            try:
                raise HTTPError("url", 404, "not found", {}, io.BytesIO())
            except HTTPError as error:
                raise blog.RequestError("team inaccessible") from error
        with patch.object(blog, "api", side_effect=inaccessible), self.assertRaises(blog.RequestError):
            blog.authorized("outsider")

    def test_nonmember_is_rejected_after_team_visibility_is_verified(self):
        def nonmember(_, path):
            if "/memberships/" not in path:
                return {}
            try:
                raise HTTPError("url", 404, "not found", {}, io.BytesIO())
            except HTTPError as error:
                raise blog.RequestError("not a member") from error
        with patch.object(blog, "api", side_effect=nonmember):
            self.assertFalse(blog.authorized("outsider"))

    def test_api_errors_do_not_authorize(self):
        with patch.object(blog, "api", side_effect=blog.RequestError("API error")), self.assertRaises(blog.RequestError):
            blog.authorized("member")


class RequestTests(unittest.TestCase):
    def test_all_types_have_valid_forms(self):
        for kind in ("troubleshooting", "security", "deprecation"):
            with self.subTest(kind=kind):
                self.assertEqual(blog.validate_request(issue(kind)), f"{kind}-blog")

    def test_incomplete_ambiguous_and_unapproved_requests_fail(self):
        missing = issue()
        missing["body"] = missing["body"].replace("https://example.com", "_No response_")
        ambiguous = issue()
        ambiguous["labels"].append({"name": "blog:security"})
        security = issue("security")
        security["body"] = security["body"].replace("- [x]", "- [ ]")
        for request in (missing, ambiguous, security):
            with self.subTest(request=request), self.assertRaises(blog.RequestError):
                blog.validate_request(request)

    def test_marked_or_assigned_requests_are_not_repeated(self):
        marked = issue()
        marked["labels"].append({"name": blog.MARKER})
        assigned = issue()
        assigned["assignees"] = [{"login": "copilot-swe-agent[bot]"}]
        self.assertIsNone(blog.validate_request(marked))
        self.assertIsNone(blog.validate_request(assigned))

    def test_unauthorized_author_cannot_reserve_or_assign(self):
        request = issue()
        request["user"]["login"] = "outsider"
        calls = []

        def fake_api(method, path, payload=None):
            calls.append((method, path))
            if "/issues/" in path:
                return request
            raise blog.RequestError("team unavailable")

        with patch.dict(os.environ, {"GITHUB_REPOSITORY": "org/repo", "ISSUE_NUMBER": "1"}), \
             patch.object(blog, "api", side_effect=fake_api), \
             patch.object(blog, "authorized", return_value=False):
            with self.assertRaises(blog.RequestError):
                blog.main()
        self.assertEqual([method for method, _ in calls], ["GET"])

    def test_authorized_request_reserves_before_assignment(self):
        calls = []
        request = issue()

        def fake_api(method, path, payload=None):
            calls.append((method, path, payload))
            if method == "GET":
                return request
            return {"assignees": [{"login": "copilot-swe-agent[bot]"}]}

        env = {"GITHUB_REPOSITORY": "org/repo", "ISSUE_NUMBER": "1", "GITHUB_DEFAULT_BRANCH": "main", "GITHUB_ACTOR": "owner"}
        with patch.dict(os.environ, env), patch.object(blog, "api", side_effect=fake_api), \
             patch.object(blog, "authorized", return_value=True):
            blog.main()
        self.assertTrue(calls[1][1].endswith("/labels"))
        self.assertTrue(calls[2][1].endswith("/assignees"))
        self.assertIn("troubleshooting-blog", calls[2][2]["agent_assignment"]["custom_instructions"])

    def test_nonmember_trigger_cannot_reserve_or_assign(self):
        calls = []

        def fake_api(method, path, payload=None):
            calls.append(method)
            return issue()

        env = {"GITHUB_REPOSITORY": "org/repo", "ISSUE_NUMBER": "1", "GITHUB_ACTOR": "outsider"}
        with patch.dict(os.environ, env), patch.object(blog, "api", side_effect=fake_api), \
             patch.object(blog, "authorized", side_effect=lambda login: login == "owner"):
            with self.assertRaises(blog.RequestError):
                blog.main()
        self.assertEqual(calls, ["GET"])

    def test_member_can_trigger_for_another_member(self):
        calls = []

        def fake_api(method, path, payload=None):
            calls.append(method)
            if method == "GET":
                return issue()
            return {"assignees": [{"login": "copilot-swe-agent[bot]"}]}

        env = {"GITHUB_REPOSITORY": "org/repo", "ISSUE_NUMBER": "1",
               "GITHUB_DEFAULT_BRANCH": "main", "GITHUB_ACTOR": "colleague"}
        with patch.dict(os.environ, env), patch.object(blog, "api", side_effect=fake_api), \
             patch.object(blog, "authorized", return_value=True) as authorized:
            blog.main()
        self.assertEqual([call.args[0] for call in authorized.call_args_list], ["owner", "colleague"])
        self.assertEqual(calls, ["GET", "POST", "POST"])


if __name__ == "__main__":
    unittest.main()
