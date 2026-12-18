import { createBrowserRouter, Navigate } from "react-router"
import { AdminLayout } from "@/app/layouts/AdminLayout"
import { PublicLayout } from "@/app/layouts/PublicLayout"
import { WorkspaceLayout } from "@/app/layouts/WorkspaceLayout"
import { GuestOnly, RequireAdmin, RequireAuth, RequireModerator, RequireSuperAdmin } from "@/app/router/guards"
import { NotFoundPage, RouteError } from "@/components/shared/states"
import {
  AcceptInvitationPage,
  ForgotPasswordPage,
  LoginPage,
  RegisterPage,
  ResetPasswordPage,
  VerifyEmailPage,
} from "@/features/auth/AuthPages"
import { AccountPage } from "@/features/account/AccountPage"
import { ArticlePage } from "@/features/articles/ArticlePage"
import { ArticlesPage, DiscoverPage } from "@/features/discovery/DiscoveryPages"
import {
  AuthorPage,
  AuthorsPage,
  CategoriesPage,
  CategoryPage,
  PublicationPage,
  PublicationsPage,
  TagPage,
  TagsPage,
} from "@/features/discovery/DirectoryPages"
import { HomePage } from "@/features/home/HomePage"
import { AboutPage } from "@/features/about/AboutPage"
import { ContactPage } from "@/features/about/ContactPage"
import { PolicyPage } from "@/features/about/PolicyPages"
import { SearchPage } from "@/features/search/SearchPage"
import { NotificationPreferencesPage, NotificationsPage } from "@/features/notifications/NotificationsPage"
import { ArticleListPage } from "@/features/editor/ArticleListPage"
import { EditorPage } from "@/features/editor/EditorPage"
import { WorkspaceHome } from "@/features/editor/WorkspaceHome"
import { MediaPage } from "@/features/media/MediaPage"
import { AuthorAnalyticsPage } from "@/features/analytics/AuthorAnalyticsPage"
import {
  MyPublicationsPage,
  NewPublicationPage,
  PublicationManagePage,
} from "@/features/publications/PublicationWorkspace"
import {
  AdminAnalyticsPage,
  AdminArticlesPage,
  AdminCategoriesPage,
  AdminCommentsPage,
  AdminDeliveryPage,
  AdminHome,
  AdminMediaPage,
  AdminReportsPage,
  AdminSearchPage,
  AdminTagsPage,
} from "@/features/administration/AdminPages"
import { AccessControlPage } from "@/features/administration/AccessControlPage"
import { MyCommentsPage } from "@/features/comments/MyCommentsPage"
import { ChatPage } from "@/features/chat/ChatPage"
import { ModerationIndex } from "@/features/administration/ModerationIndex"
import { JournalPage } from "@/features/journal/JournalPage"
import {
  AuthorApplicationPage,
  BookmarksPage,
  FollowingFeedPage,
} from "@/features/reader/ReaderPages"
import { AuthorApplicationsPage } from "@/features/administration/AuthorApplicationsPage"

export const router = createBrowserRouter([
  {
    path: "/",
    element: <PublicLayout />,
    errorElement: <RouteError />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "about", element: <AboutPage /> },
      { path: "contact", element: <ContactPage /> },
      { path: "terms", element: <PolicyPage policy="terms" /> },
      { path: "privacy", element: <PolicyPage policy="privacy" /> },
      { path: "community-guidelines", element: <PolicyPage policy="community" /> },
      { path: "journal", element: <JournalPage /> },
      { path: "articles", element: <ArticlesPage /> },
      { path: "articles/:slug", element: <ArticlePage /> },
      { path: "discover/:feed", element: <DiscoverPage /> },
      { path: "authors", element: <AuthorsPage /> },
      { path: "authors/:username", element: <AuthorPage /> },
      { path: "publications", element: <PublicationsPage /> },
      { path: "publications/:slug", element: <PublicationPage /> },
      { path: "categories", element: <CategoriesPage /> },
      { path: "categories/:slug", element: <CategoryPage /> },
      { path: "tags", element: <TagsPage /> },
      { path: "tags/:slug", element: <TagPage /> },
      { path: "search", element: <SearchPage /> },
      { path: "verify-email", element: <VerifyEmailPage /> },
      { path: "forgot-password", element: <ForgotPasswordPage /> },
      { path: "reset-password", element: <ResetPasswordPage /> },
      {
        element: <GuestOnly />,
        children: [
          { path: "login", element: <LoginPage /> },
          { path: "register", element: <RegisterPage /> },
        ],
      },
      {
        element: <RequireAuth />,
        children: [
          { path: "account", element: <AccountPage /> },
          { path: "bookmarks", element: <BookmarksPage /> },
          { path: "following", element: <FollowingFeedPage /> },
          { path: "author-application", element: <AuthorApplicationPage /> },
          { path: "notifications", element: <NotificationsPage /> },
          { path: "notifications/preferences", element: <NotificationPreferencesPage /> },
          { path: "invitations/accept", element: <AcceptInvitationPage /> },
        ],
      },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
  {
    path: "/admin",
    element: <RequireAuth />,
    errorElement: <RouteError />,
    children: [
      {
        element: <RequireAdmin />,
        children: [
          {
            element: <AdminLayout />,
            children: [
              { index: true, element: <AdminHome /> },
              { path: "analytics", element: <AdminAnalyticsPage /> },
              { path: "articles", element: <AdminArticlesPage /> },
              { path: "categories", element: <AdminCategoriesPage /> },
              { path: "tags", element: <AdminTagsPage /> },
              { path: "comments", element: <AdminCommentsPage /> },
              { path: "reports", element: <AdminReportsPage /> },
              { path: "media", element: <AdminMediaPage /> },
              { path: "search", element: <AdminSearchPage /> },
              { path: "delivery", element: <AdminDeliveryPage /> },
              { path: "author-applications", element: <AuthorApplicationsPage /> },
              {
                element: <RequireSuperAdmin />,
                children: [{ path: "access-control", element: <AccessControlPage /> }],
              },
            ],
          },
        ],
      },
    ],
  },
  {
    path: "/moderation",
    element: <RequireAuth />,
    errorElement: <RouteError />,
    children: [
      {
        element: <RequireModerator />,
        children: [
          {
            element: <AdminLayout moderationOnly />,
            children: [
              { index: true, element: <ModerationIndex /> },
              { path: "articles", element: <AdminArticlesPage moderationOnly /> },
              { path: "comments", element: <AdminCommentsPage /> },
              { path: "reports", element: <AdminReportsPage /> },
            ],
          },
        ],
      },
    ],
  },
  {
    path: "/workspace",
    element: <RequireAuth />,
    errorElement: <RouteError />,
    children: [
      {
        element: <WorkspaceLayout />,
        children: [
          { index: true, element: <WorkspaceHome /> },
          { path: "articles", element: <ArticleListPage /> },
          { path: "articles/new", element: <EditorPage /> },
          { path: "articles/:id", element: <EditorPage /> },
          { path: "media", element: <MediaPage /> },
          { path: "analytics", element: <AuthorAnalyticsPage /> },
          { path: "messages", element: <ChatPage /> },
          { path: "publications", element: <MyPublicationsPage /> },
          { path: "publications/new", element: <NewPublicationPage /> },
          { path: "publications/:id", element: <PublicationManagePage /> },
          { path: "comments", element: <MyCommentsPage /> },
        ],
      },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
])
