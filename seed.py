from datetime import timedelta as td
from django.utils import timezone
from authentication.models import ApiKey
from users.models import User
from projects.models import Project
from projects.permissions import ObjectPermission
from posts.models import Post
from questions.models import Question, GroupOfQuestions, Conditional

now = timezone.now()
bot = User.objects.create_user(username="testbot", email="b@example.invalid", password="x", is_bot=True)
key = ApiKey.objects.create(user=bot)
site = Project.objects.filter(type=Project.ProjectTypes.SITE_MAIN).first() or Project.objects.create(
    type=Project.ProjectTypes.SITE_MAIN, name="main", default_permission=ObjectPermission.FORECASTER)
t = Project.objects.create(type=Project.ProjectTypes.TOURNAMENT, name="Local test", slug="local-test",
                           default_permission=ObjectPermission.FORECASTER,
                           bot_leaderboard_status=Project.BotLeaderboardStatus.BOTS_ONLY)

def q(title, type, group=None, **kw):
    return Question.objects.create(title=title, type=type, group=group, open_time=now - td(days=1),
        scheduled_close_time=now + td(days=20), scheduled_resolve_time=now + td(days=30),
        cp_reveal_time=now + td(days=2), **kw)

def post(title, question=None, group=None, conditional=None):
    p = Post.objects.create(title=title, author=bot, question=question, group_of_questions=group,
        conditional=conditional,
        default_project=t, curation_status=Post.CurationStatus.APPROVED, published_at=now - td(days=1),
        open_time=now - td(days=1), scheduled_close_time=now + td(days=20),
        scheduled_resolve_time=now + td(days=30))
    p.sync_question_post_fk()
    p.update_pseudo_materialized_fields()

text = dict(description="Local test question.", resolution_criteria="Resolves by the test operator.")
num = dict(range_min=0, range_max=100, open_lower_bound=False, open_upper_bound=True)
post("binary", q("binary", "binary", **text))
post("choice", q("choice", "multiple_choice", options=["A", "B", "C"], **text))
post("numeric", q("numeric", "numeric", unit="units", **num, **text))
post("log", q("log", "numeric", range_min=1, range_max=1000, zero_point=0, open_lower_bound=True, open_upper_bound=True, **text))
post("discrete", q("discrete", "discrete", range_min=-0.5, range_max=5.5, inbound_outcome_count=6,
                   open_lower_bound=False, open_upper_bound=True, **text))
ts = now.timestamp()
post("date", q("date", "date", range_min=ts, range_max=ts + 86400 * 365, open_lower_bound=False, open_upper_bound=True, **text))
g = GroupOfQuestions.objects.create(**text)
for i, n in enumerate(["g1", "g2", "g3", "g4", "g5"]):
    q(n, "binary", group=g, label=n, group_rank=i, description="", resolution_criteria="")
post("group", group=g)
# "child, if the condition resolves yes / no"
parent, child = q("condition", "binary", **text), q("child", "binary", **text)
post("condition", parent)
post("child", child)
# high id: clients (forecasting-tools) use it as the question id, it must not collide with one
post("conditional", conditional=Conditional.objects.create(id=900001, condition=parent, condition_child=child,
     question_yes=q("if yes", "binary", **text), question_no=q("if no", "binary", **text)))
print("TOKEN", key.key)
