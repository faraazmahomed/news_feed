News Feed Capstone (news_feed)
A Django and Django REST Framework (DRF) application backed by MariaDB (newsfeed_db) supporting role-based workflows across Reader, Journalist, and Editor users alongside Publisher organizations, curated newsletters, token/session authentication, and REST/webhook endpoints.


Architecture & Domain Overview
Custom User Model (news_feed.User): Extends AbstractUser with Role choices (reader, editor, journalist), publisher_subs, and journalist_subs. Automatically clears subscriptions when a user is not a reader and syncs users to matching Group records (Reader, Editor, Journalist).
Publisher Model (news_feed.Publisher): Represents news organizations with name, editors, and journalists, linked via foreign key from Article.
Article Model (news_feed.Article): Stores title, content, author, publisher, created_at, and approved (default=False), with can_approve_article permission and clean()/save() validation requiring a journalist author or publisher.
Newsletter Model (news_feed.Newsletter): Groups curated Article entries under title, description, created_at, and author.
Permissions & Serialization: Enforces role checks in ArticleRolePermission, is_editor_user, and is_journalist_user, and restricts approved changes in ArticleSerializer to editors.


MariaDB Setup (Windows PowerShell)
Ensure the MariaDB service is running and newsfeed_db (utf8mb4 / utf8mb4_unicode_ci) exists with privileges granted to newsfeed_user on localhost and 127.0.0.1.
In your project PowerShell session (C:\Users\Faraaz\Documents\Workspace\Capstone with .venv active), set the database environment variables before running Django commands:

$env:DB_NAME = "newsfeed_db"
$env:DB_USER = "newsfeed_user"
$env:DB_PASSWORD = 'joh@NNESBURG85'
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "3306"


Running Migrations, Checks & Server
python manage.py makemigrations
python manage.py migrate
python manage.py check
python manage.py test
python manage.py runserver


Web & API Endpoints (news_feed)
Web Views
/register/ (register_reader) — Register a reader account and log in.
/ (article_list) — View approved articles (or all articles for editors/managers).
/articles/new/ (article_create) — Create a new article (add_article permission).
/articles/review/ (article_review_list) — Review pending and all articles (editors only).
/articles/<int:pk>/approve/ (article_approve) — Approve an article (POST, editors only).
/newsletters/ (newsletter_list) — List newsletters (view_newsletter permission).
/newsletters/new/ (newsletter_create) — Create a newsletter (add_newsletter permission).
REST & Webhook APIs
POST /api/token/ (TokenLoginView) — Authenticate with username and password to retrieve a DRF auth token.
GET, POST /api/articles/ (ArticleListCreateAPIView) — List approved articles or create an article (journalists only on POST).
GET /api/articles/subscribed/ (SubscribedArticlesAPIView) — List approved articles from publisher_subs and journalist_subs for the authenticated user.
GET, PUT, DELETE /api/articles/<int:pk>/ (ArticleDetailAPIView) — Retrieve, update, or delete an article subject to ArticleRolePermission.
POST /api/approved/ (approved_article_api) — JSON webhook receiver for approved article payloads.
