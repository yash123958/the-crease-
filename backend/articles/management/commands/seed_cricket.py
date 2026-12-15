from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import AuthorProfile
from articles.models import Article, Bookmark, Category, Comment, Like

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed starter Indian cricket blogs safely without erasing user-created articles unless --reset is passed.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Wipe all existing articles/engagement and re-seed only the 3 starter posts.',
        )

    def handle(self, *args, **options):
        reset = options.get('reset', False)

        if reset:
            Comment.objects.all().delete()
            Like.objects.all().delete()
            Bookmark.objects.all().delete()
            Article.objects.all().delete()
            User.objects.filter(
                username__in=[
                    'arjun_menon',
                    'ananya_deshmukh',
                    'vikram_bhatia',
                    'claire_ashford',
                    'devon_kallis',
                    'cricket_fan',
                ]
            ).delete()
            Category.objects.all().delete()

        categories_data = [
            {
                'name': 'Test & Red-Ball',
                'slug': 'test-red-ball',
                'description': 'Chepauk turners, SG seam craft, and five-day Test cricket.',
                'accent_color': '#1D4ED8',
            },
            {
                'name': 'IPL & T20',
                'slug': 'ipl-t20',
                'description': 'Wankhede nights, powerplay firepower, and death-over tactics.',
                'accent_color': '#EA580C',
            },
            {
                'name': 'Tactics & Analytics',
                'slug': 'tactics-analytics',
                'description': 'Matchup telemetry, wagon wheels, and spin blueprints.',
                'accent_color': '#059669',
            },
        ]

        categories = {}
        for item in categories_data:
            cat, _ = Category.objects.get_or_create(slug=item['slug'], defaults=item)
            categories[item['slug']] = cat

        yash, created = User.objects.get_or_create(
            username='yash_joshi',
            defaults={
                'email': 'yash.joshi@indiancrease.in',
                'first_name': 'Yash',
                'last_name': 'Joshi',
                'is_active': True,
            },
        )
        if created:
            yash.set_password('Cricket2026!')
            yash.save()

        profile, profile_created = AuthorProfile.objects.get_or_create(user=yash)
        if profile_created:
            profile.byline_title = 'Cricket Writer & Analyst'
            profile.favorite_team = 'India'
            profile.bio = 'Writing on Indian Test cricket, IPL tactical matchups, and modern white-ball strategy.'
            profile.avatar_color = '#1D4ED8'
            profile.save()

        if not reset and Article.objects.exists():
            self.stdout.write(
                self.style.WARNING(
                    'Existing articles found — skipped seeding to preserve your blogs. Pass --reset only if you want to wipe and restore starter posts.'
                )
            )
            return

        now = timezone.now()
        articles_data = [
            {
                'slug': 'twilight-at-chepauk-conquering-day-five-turners',
                'author': yash,
                'category': categories['test-red-ball'],
                'title': 'Twilight at Chepauk: How Soft Hands and Spin-Reading Conquer Day-Five Turners',
                'subtitle': 'When the red SG ball bites out of dusty Chennai footmarks, survival becomes an art of footwork and nerve.',
                'excerpt': 'On a crumbling Day Five surface at Chepauk, the difference between panic and mastery lies in trusting your feet and reading overspin out of the hand.',
                'cover_image_url': './images/cover-leather-willow.jpg',
                'tags': 'Test Cricket, Chepauk, SG Ball, Spin Batting, India',
                'status': Article.STATUS_PUBLISHED,
                'is_featured': True,
                'views_count': 1420,
                'published_at': now - timedelta(hours=4),
                'content': """## Where Subcontinent Temperament Is Tested

There is no sound in Indian cricket quite like the roar rising from the M. A. Chidambaram Stadium stands when an off-spinner pitches one into the rough outside leg stump on the final afternoon of a Test match. Dust puffs gently into the humid sea breeze, short leg and silly point crouch within whispering distance, and every defensive stride carries the weight of a series.

Great Indian batters against turning tracks rarely stay glued to the crease. Instead of lunging blindly at the pitch of the ball, they watch the bowler's wrist in flight—separating the top-spinner that skids on from the sharp off-break that leaps off a worn crack.

> "On a fifth-day Chepauk surface, your safest shot is either right at the pitch of the ball or deep inside your crease—never half-committed in between."

### Three Pillars of Playing Spin in India

1. **Silky Bottom-Hand Control:** Softening the grip at impact ensures bat-pad edges drop dead beside the pitch rather than ballooning to short leg.
2. **Using the Crease Depth:** Stepping back calmly turns awkward good-length deliveries into manageable singles into the leg-side pockets.
3. **Sweeping With Geometry:** Mixing the conventional sweep with the lap behind square breaks a spinner's rhythm and forces the captain to spread the ring.

As floodlights flicker on above the Bay of Bengal coast, batting out a fourth innings at Chepauk remains one of sport’s purest examinations of nerve.""",
            },
            {
                'slug': 'under-wankhede-floodlights-ipl-death-overs-chess',
                'author': yash,
                'category': categories['ipl-t20'],
                'title': 'Under the Wankhede Floodlights: Why Pace-Off Hard Lengths Are Winning IPL Death Overs',
                'subtitle': 'With heavy Mumbai dew and Chinnaswamy-sized hitting arcs, Indian T20 quicks have rewritten overs 17 to 20.',
                'excerpt': 'As finishers stand deeper in the crease to scoop full balls over fine leg, pace-off cutters into the pitch have become the sharpest counter.',
                'cover_image_url': './images/cover-t20-floodlights.jpg',
                'tags': 'IPL, Wankhede, Death Bowling, T20 Tactics, Mumbai',
                'status': Article.STATUS_PUBLISHED,
                'is_featured': False,
                'views_count': 1180,
                'published_at': now - timedelta(days=1, hours=3),
                'content': """## Outsmarting the Finishers in Dew

Ask any fast bowler stepping up to bowl the 19th over at Wankhede Stadium or M. Chinnaswamy Stadium and they will tell you the same truth: a wet white ball and a 65-metre boundary leave zero margin for predictable lengths. For years, the yorker was king—until Indian power-hitters began backing away or shuffling across off stump to launch low full tosses into the upper tier.

The tactical counter has been surgical. Instead of bowling every ball at 142 kph at the toes, India’s premier death specialists now disguise a knuckleball or back-of-the-hand cutter pulled back to a seven-metre hard length outside off.

### What IPL Matchup Data Reveals

* **Protecting the Longer Boundary:** Forcing batters to hit against the angle toward deep mid-wicket when the straight hit is shorter cuts boundary conversion dramatically.
* **Wide Lines After a Six:** Immediately switching to a wide slow yorker after a maximum disrupts a finisher’s pre-planned swing arc.
* **Impact Player Pressure:** With batting depth stretching to number eight, dot balls in over 17 are now worth double in expected win probability.

Under the roar of 33,000 fans in Mumbai, T20 death bowling has evolved into high-speed geometry.""",
            },
            {
                'slug': 'decoding-middle-overs-squeeze-indian-wrist-spinners',
                'author': yash,
                'category': categories['tactics-analytics'],
                'title': 'Decoding the Middle-Overs Squeeze: How Indian Wrist-Spinners Break T20 Partnerships',
                'subtitle': 'Why drift, wider seam-angles, and brave flight between overs 7 and 15 decide modern white-ball matches.',
                'excerpt': 'Even on flat Indian batting decks, wrist-spinners who dare to toss the ball above the batter’s eyeline create wickets out of thin air.',
                'cover_image_url': './images/cover-tactics-wagon.jpg',
                'tags': 'Analytics, Wrist Spin, IPL, Middle Overs, Wagon Wheel',
                'status': Article.STATUS_PUBLISHED,
                'is_featured': False,
                'views_count': 940,
                'published_at': now - timedelta(days=2, hours=5),
                'content': """## Why Flight Still Beats Flat Darts

On high-scoring nights in Hyderabad, Ahmedabad, or Bengaluru, defensive finger spinners often get lined up down the ground. Yet wrist-spinners continue to walk away with 3 for 28 in four-over spells. The secret shows up vividly on modern ball-tracking wagon wheels: **late drift away from the right-hander combined with a deceptive wrong-un**.

When a wrist-spinner slows the pace from 92 kph down to 81 kph and gives the ball extra revolutions, the batter’s bat face arrives early, slicing leading edges toward cover point.

> "You don’t contain a set T20 batter by bowling quicker into their arc; you beat them by changing where the ball lands after they start swinging."

### Key Metrics From the Middle Phase

1. **Dot-Ball Clusters:** Two consecutive dots against wrist spin lift false-shot likelihood on the third ball above 34%.
2. **Stump-to-Stump Wrong-Uns:** Attacking the inside edge keeps both bowled and LBW active even on true pitches.
3. **Boundary-Side Protection:** Placing deep extra cover slightly squarer traps the inside-out loft.

Analytics only confirms what Indian spin legends always knew: courage in the air wins matches.""",
            },
        ]

        for item in articles_data:
            Article.objects.get_or_create(slug=item['slug'], defaults=item)

        self.stdout.write(self.style.SUCCESS('Successfully seeded 3 Indian cricket blogs for Yash Joshi.'))
