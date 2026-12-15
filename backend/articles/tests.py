from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Article, Category

User = get_user_model()


class CricketBlogAPITests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name='Test Cricket',
            slug='test-cricket',
            description='Red ball cricket',
        )
        self.author = User.objects.create_user(
            username='writer1',
            email='writer1@example.com',
            password='Password123!',
            first_name='Aarav',
            last_name='Shah',
        )
        self.reader = User.objects.create_user(
            username='reader1',
            email='reader1@example.com',
            password='Password123!',
            first_name='Maya',
            last_name='Patel',
        )
        self.published_article = Article.objects.create(
            author=self.author,
            category=self.category,
            title='Mastering Swing in Overcast Conditions',
            content='A detailed examination of wrist position, seam tilt, and patience on green pitches.',
            status=Article.STATUS_PUBLISHED,
            is_featured=True,
        )
        self.draft_article = Article.objects.create(
            author=self.author,
            category=self.category,
            title='Unfinished Notes on Reverse Swing',
            content='Scuffed leather, crosswind angles, and old-ball craft in the final session.',
            status=Article.STATUS_DRAFT,
        )

    def _auth_as(self, identifier, password='Password123!'):
        resp = self.client.post('/api/auth/login/', {'username': identifier, 'password': password})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {resp.data['token']}")
        return resp.data

    def test_register_login_and_profile_update(self):
        reg = self.client.post(
            '/api/auth/register/',
            {
                'username': 'newfan',
                'email': 'newfan@example.com',
                'first_name': 'Liam',
                'last_name': 'Brooks',
                'password': 'StrongPassword123!',
                'password_confirm': 'StrongPassword123!',
                'favorite_team': 'New Zealand',
            },
        )
        self.assertEqual(reg.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', reg.data)

        # Login with email
        login_data = self._auth_as('newfan@example.com', 'StrongPassword123!')
        self.assertEqual(login_data['user']['username'], 'newfan')

        patch = self.client.patch('/api/auth/me/', {'byline_title': 'Club All-Rounder'})
        self.assertEqual(patch.status_code, status.HTTP_200_OK)
        self.assertEqual(patch.data['byline_title'], 'Club All-Rounder')

    def test_draft_privacy_and_public_listing(self):
        # Anonymous sees only published article
        resp = self.client.get('/api/articles/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        slugs = [item['slug'] for item in resp.data['results']]
        self.assertIn(self.published_article.slug, slugs)
        self.assertNotIn(self.draft_article.slug, slugs)

        # Non-author cannot read draft
        self._auth_as('reader1')
        draft_resp = self.client.get(f'/api/articles/{self.draft_article.slug}/')
        self.assertEqual(draft_resp.status_code, status.HTTP_404_NOT_FOUND)

        # Author can read own draft and see it in /my/
        self._auth_as('writer1')
        own_draft = self.client.get(f'/api/articles/{self.draft_article.slug}/')
        self.assertEqual(own_draft.status_code, status.HTTP_200_OK)
        my_list = self.client.get('/api/articles/my/?status=draft')
        self.assertEqual(my_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(my_list.data['results']), 1)

    def test_create_edit_publish_unpublish_and_permissions(self):
        self._auth_as('writer1')
        create_resp = self.client.post(
            '/api/articles/',
            {
                'title': 'Spin Bowling in the Fourth Innings',
                'subtitle': 'Drift, drop, and natural variation.',
                'category_id': self.category.id,
                'content': 'Spin bowlers thrive when rough patches open up outside off stump on day four.',
                'status': 'draft',
            },
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        slug = create_resp.data['slug']
        self.assertEqual(create_resp.data['status'], 'draft')

        # Non-author cannot edit or publish
        self._auth_as('reader1')
        forbidden = self.client.post(f'/api/articles/{slug}/publish/')
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Author publishes & edits
        self._auth_as('writer1')
        pub_resp = self.client.post(f'/api/articles/{slug}/publish/')
        self.assertEqual(pub_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(pub_resp.data['status'], 'published')
        self.assertIsNotNone(pub_resp.data['published_at'])

        unpub_resp = self.client.post(f'/api/articles/{slug}/unpublish/')
        self.assertEqual(unpub_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(unpub_resp.data['status'], 'draft')

    def test_likes_bookmarks_and_comments(self):
        self._auth_as('reader1')
        slug = self.published_article.slug

        # Like toggle
        like_on = self.client.post(f'/api/articles/{slug}/like/')
        self.assertEqual(like_on.status_code, status.HTTP_200_OK)
        self.assertTrue(like_on.data['liked'])
        self.assertEqual(like_on.data['likes_count'], 1)

        like_off = self.client.post(f'/api/articles/{slug}/like/')
        self.assertFalse(like_off.data['liked'])
        self.assertEqual(like_off.data['likes_count'], 0)

        # Bookmark toggle + list
        bm_on = self.client.post(f'/api/articles/{slug}/bookmark/')
        self.assertTrue(bm_on.data['bookmarked'])
        bm_list = self.client.get('/api/articles/bookmarks/')
        self.assertEqual(len(bm_list.data['results']), 1)

        # Comment create + delete
        comment_resp = self.client.post(
            f'/api/articles/{slug}/comments/',
            {'body': 'Brilliant analysis of late swing!'},
        )
        self.assertEqual(comment_resp.status_code, status.HTTP_201_CREATED)
        comment_id = comment_resp.data['id']

        del_resp = self.client.delete(f'/api/articles/{slug}/comments/{comment_id}/')
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)

    def test_seed_cricket_preserves_existing_articles_without_reset(self):
        initial_count = Article.objects.count()
        call_command('seed_cricket')
        self.assertEqual(Article.objects.count(), initial_count)
        self.assertTrue(Article.objects.filter(slug=self.published_article.slug).exists())

    def test_change_password_success_and_validation(self):
        self._auth_as('writer1')

        # Wrong current password
        bad_current = self.client.post(
            '/api/auth/change-password/',
            {
                'current_password': 'WrongPassword!',
                'new_password': 'UpdatedPassword99!',
                'new_password_confirm': 'UpdatedPassword99!',
            },
        )
        self.assertEqual(bad_current.status_code, status.HTTP_400_BAD_REQUEST)

        # Mismatched confirmation
        mismatch = self.client.post(
            '/api/auth/change-password/',
            {
                'current_password': 'Password123!',
                'new_password': 'UpdatedPassword99!',
                'new_password_confirm': 'DifferentPassword99!',
            },
        )
        self.assertEqual(mismatch.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid password change
        ok = self.client.post(
            '/api/auth/change-password/',
            {
                'current_password': 'Password123!',
                'new_password': 'UpdatedPassword99!',
                'new_password_confirm': 'UpdatedPassword99!',
            },
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.assertIn('token', ok.data)

        # Old password rejected, new password accepted
        self.client.credentials()
        old_login = self.client.post('/api/auth/login/', {'username': 'writer1', 'password': 'Password123!'})
        self.assertEqual(old_login.status_code, status.HTTP_400_BAD_REQUEST)
        self._auth_as('writer1', 'UpdatedPassword99!')

        # Logout invalidates token
        logout_resp = self.client.post('/api/auth/logout/')
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)
        me_after_logout = self.client.get('/api/auth/me/')
        self.assertEqual(me_after_logout.status_code, status.HTTP_401_UNAUTHORIZED)
