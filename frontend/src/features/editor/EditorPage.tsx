import { useEffect, useMemo, useRef, useState, type FormEvent } from "react"
import { Link, useBlocker, useNavigate, useParams, useSearchParams } from "react-router"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"
import { ArticleBody } from "@/components/shared/ArticleBody"
import { Badge } from "@/components/ui/Badge"
import { Button } from "@/components/ui/Button"
import { EmptyState } from "@/components/ui/EmptyState"
import { ErrorState } from "@/components/ui/ErrorState"
import { Field } from "@/components/ui/Field"
import { Input } from "@/components/ui/Input"
import { Select } from "@/components/ui/Select"
import { Textarea } from "@/components/ui/Textarea"
import { useAuth } from "@/hooks/useAuth"
import { useContentPermissions } from "@/hooks/useContentPermissions"
import { usePageTitle } from "@/hooks/usePageTitle"
import { toApiError } from "@/lib/errors"
import { mediaFileError, statusTone } from "@/features/editor/article-desk"
import { formatDateTime } from "@/lib/format"
import { preferredVariant, resolveMediaUrl } from "@/lib/media-url"
import {
  canDecideReview,
  canPublishArticle,
  canStartReview,
  canSubmitOwnArticle,
  canUnpublishArticle,
} from "@/features/publications/publication-desk"
import {
  approvePost,
  archivePost,
  createDraft,
  deletePost,
  listRevisions,
  publishPost,
  rejectPost,
  readMine,
  requestChanges,
  startReview,
  submitPost,
  unpublishPost,
  updatePost,
} from "@/services/content"
import { editorialDetail } from "@/services/content"
import { myMedia, uploadMedia } from "@/services/media"
import { managePublication, myPublications } from "@/services/publications"
import { categoryTree, createTag, listTags } from "@/services/taxonomy"
import type { CategoryNode, EditorialPostDetail, PostRead } from "@/types/api"

function flatten(nodes: CategoryNode[], prefix = ""): Array<{ id: string; label: string }> {
  return nodes.flatMap((node) => [
    { id: node.id, label: `${prefix}${node.name}` },
    ...flatten(node.children, `${prefix}${node.name} / `),
  ])
}

export function EditorPage() {
  const { id } = useParams()
  const isNew = !id || id === "new"
  const [params] = useSearchParams()
  const publicationHint = params.get("publication")
  const { user } = useAuth()
  const permissions = useContentPermissions()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const canOwnList =
    permissions.can("posts.create") ||
    permissions.can("posts.update_own") ||
    permissions.can("posts.update_any")
  usePageTitle(isNew ? "New article" : "Edit article")
  const existing = useQuery({
    queryKey: ["editor", id, publicationHint],
    enabled: !isNew && (canOwnList || Boolean(publicationHint)),
    queryFn: async () => {
      if (publicationHint) return editorialDetail(publicationHint, id!)
      const mine = await readMine(id!)
      if (!mine.publication_id) return mine
      try {
        return await editorialDetail(mine.publication_id, id!)
      } catch {
        return mine
      }
    },
  })
  const categories = useQuery({ queryKey: ["categories"], queryFn: categoryTree })
  const tags = useQuery({ queryKey: ["tags", 1], queryFn: () => listTags(1) })
  const publications = useQuery({
    queryKey: ["my-publications"],
    queryFn: () => myPublications(1),
    enabled: Boolean(user),
  })
  const media = useQuery({
    queryKey: ["media", "mine"],
    queryFn: () => myMedia(1),
    enabled: canOwnList,
  })
  const revisions = useQuery({
    queryKey: ["revisions", id],
    queryFn: () => listRevisions(id!),
    enabled: !isNew && canOwnList,
  })
  const [draft, setDraft] = useState<Partial<PostRead> & { tag_ids?: string[]; publication_id?: string | null }>({})
  const [dirty, setDirty] = useState(false)
  const [preview, setPreview] = useState(false)
  const [progress, setProgress] = useState<number | null>(null)
  const [reason, setReason] = useState("")
  const [tagQuery, setTagQuery] = useState("")
  const [saving, setSaving] = useState(false)
  const contentRef = useRef<HTMLTextAreaElement>(null)
  const blocker = useBlocker(dirty)

  const loaded = existing.data
  const loadedKey = loaded ? `${loaded.id}:${loaded.updated_at}` : ""
  const [syncedKey, setSyncedKey] = useState("")
  if (loaded && loadedKey !== syncedKey) {
    setSyncedKey(loadedKey)
    setDraft({
      ...loaded,
      tag_ids: loaded.tags.map((tag) => tag.id),
      publication_id: loaded.publication_id,
    })
    setDirty(false)
  }

  useEffect(() => {
    if (blocker.state === "blocked") {
      const leave = window.confirm("Leave with unsaved changes?")
      if (leave) blocker.proceed()
      else blocker.reset()
    }
  }, [blocker])

  useEffect(() => {
    const onLeave = (event: BeforeUnloadEvent) => {
      if (!dirty) return
      event.preventDefault()
    }
    window.addEventListener("beforeunload", onLeave)
    return () => window.removeEventListener("beforeunload", onLeave)
  }, [dirty])

  const categoryOptions = useMemo(() => flatten(categories.data ?? []), [categories.data])
  const post = existing.data
  const events = post && "events" in post ? (post as EditorialPostDetail).events : []
  const publicationId = post?.publication_id || (isNew ? publicationHint : null)
  const isArticleAuthor = Boolean(user && post && post.author.id === user.id)
  const canChangeFeaturedImage =
    isNew || isArticleAuthor || permissions.can("posts.update_any")
  const membership = useQuery({
    queryKey: ["publication-manage", publicationId],
    queryFn: () => managePublication(publicationId!),
    enabled: Boolean(publicationId) && Boolean(user),
    retry: false,
  })
  const publicationRole = membership.data?.caller_role
  const hintedPublication = isNew && publications.data?.items.some((item) => item.id === publicationHint && item.membership_status === "active") ? publicationHint : null
  const selectedPublication = draft.publication_id ?? hintedPublication
  function update(partial: Record<string, unknown>) {
    setDraft((current) => ({ ...current, ...partial }))
    setDirty(true)
  }
  const payload = () => ({
    title: draft.title,
    subtitle: draft.subtitle || null,
    excerpt: draft.excerpt || null,
    content: draft.content ?? "",
    slug: isNew ? undefined : draft.slug,
    category_id: draft.category?.id || null,
    tag_ids: draft.tag_ids ?? [],
    allow_comments: draft.allow_comments ?? true,
    is_featured: draft.is_featured ?? false,
    meta_title: draft.meta_title || null,
    meta_description: draft.meta_description || null,
    ...(canChangeFeaturedImage
      ? {
          featured_image: draft.featured_image_media ? null : draft.featured_image || null,
          featured_image_id: draft.featured_image_media?.id || null,
        }
      : {}),
    publication_id: isNew ? selectedPublication || null : undefined,
  })
  async function save(event?: FormEvent) {
    event?.preventDefault()
    if (!draft.title?.trim()) {
      toast.error("Title is required.")
      throw new Error("Title is required.")
    }
    setSaving(true)
    try {
      const body = payload()
      const saved = isNew ? await createDraft(body) : await updatePost(id!, body)
      setDirty(false)
      toast.success(isNew ? "Draft created." : "Saved.")
      await queryClient.invalidateQueries({ queryKey: ["mine"] })
      await queryClient.invalidateQueries({ queryKey: ["posts"] })
      if (isNew) {
        const next = saved.publication_id ? `?publication=${saved.publication_id}` : ""
        navigate(`/workspace/articles/${saved.id}${next}`, { replace: true })
      }
      else {
        await queryClient.invalidateQueries({ queryKey: ["editor", id] })
        await queryClient.invalidateQueries({ queryKey: ["revisions", id] })
      }
      return saved
    } catch (error) {
      if (error instanceof Error && error.message === "Title is required.") throw error
      toast.error(toApiError(error).message)
      throw error
    } finally {
      setSaving(false)
    }
  }
  async function act(action: () => Promise<PostRead>, message: string, confirmText: string) {
    if (!window.confirm(confirmText)) return
    try {
      if (dirty) await save()
      const saved = await action()
      toast.success(message)
      setDraft((current) => ({ ...current, ...saved, tag_ids: saved.tags.map((tag) => tag.id) }))
      setDirty(false)
      await queryClient.invalidateQueries({ queryKey: ["editor", id] })
      await queryClient.invalidateQueries({ queryKey: ["mine"] })
      await queryClient.invalidateQueries({ queryKey: ["posts"] })
      await queryClient.invalidateQueries({ queryKey: ["discovery"] })
      await queryClient.invalidateQueries({ queryKey: ["article", saved.slug] })
    } catch (error) {
      if (error instanceof Error && error.message === "Title is required.") return
      toast.error(toApiError(error).message)
    }
  }
  function format(before: string, after: string) {
    const field = contentRef.current
    const value = draft.content ?? ""
    const start = field?.selectionStart ?? value.length
    const end = field?.selectionEnd ?? value.length
    const selected = value.slice(start, end) || "text"
    const next = `${value.slice(0, start)}${before}${selected}${after}${value.slice(end)}`
    update({ content: next })
    requestAnimationFrame(() => {
      field?.focus()
      const cursor = start + before.length + selected.length + after.length
      field?.setSelectionRange(cursor, cursor)
    })
  }
  if (!isNew && existing.isLoading) return <div className="h-40 animate-pulse rounded-3xl bg-line" />
  if (permissions.isLoading) return <div className="h-40 animate-pulse rounded-3xl bg-line" />
  if (permissions.error) return <ErrorState error={permissions.error} />
  if (
    (isNew && !permissions.can("posts.create")) ||
    (!isNew && !canOwnList && !publicationHint)
  ) {
    return (
      <EmptyState
        title="Author access required"
        body="Your account does not have permission to create or edit articles."
      />
    )
  }
  if (!isNew && existing.error) return <p>{toApiError(existing.error).message}</p>
  const image =
    preferredVariant(draft.featured_image_media?.variants) ||
    resolveMediaUrl(draft.featured_image)
  const canPublish = Boolean(post && canPublishArticle({
    publicationId: post.publication_id,
    role: publicationRole,
    requiresReview: membership.data?.requires_review,
    editorial: post.editorial_status,
    status: post.status,
    isAuthor: isArticleAuthor,
  }))
  return (
    <form className="grid gap-6" onSubmit={(event) => { void save(event).catch(() => undefined) }}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/workspace/articles" className="text-sm text-ink-soft">← Back to Articles</Link>
        <div className="flex flex-wrap items-center gap-2">
          <p className="text-sm text-ink-soft" role="status">{saving ? "Saving…" : dirty ? "Unsaved changes" : "Saved"}</p>
          <Button type="submit" variant="secondary" disabled={saving}>Save Draft</Button>
          <Button type="button" variant="secondary" onClick={() => setPreview((value) => !value)}>{preview ? "Edit" : "Preview"}</Button>
          {canPublish ? <Button type="button" onClick={() => act(() => publishPost(id!), "Published.", post?.publication_id ? "Publish this article for the publication?" : "Publish this draft? It becomes public.")}>Publish Article</Button> : null}
        </div>
      </div>
      {post?.editorial_status ? <p className="text-sm text-ink-soft">Editorial state: {post.editorial_status.replaceAll("_", " ")}</p> : null}
      {post?.status === "archived" ? <p className="text-sm text-ink-soft">This article is archived. The API has no restore transition, so it stays out of public listings.</p> : null}
      {preview ? (
        <article>
          {image ? <img src={image} alt="" className="mb-6 max-h-[28rem] w-full rounded-3xl object-cover" /> : null}
          <h1 className="font-display text-5xl">{draft.title || "Untitled"}</h1>
          {draft.excerpt ? <p className="mt-3 text-ink-soft">{draft.excerpt}</p> : null}
          <div className="mt-6"><ArticleBody content={draft.content || ""} /></div>
        </article>
      ) : (
        <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_320px]">
          <div className="rounded-[2rem] border border-line bg-paper-raised p-5">
            <Input id="title" aria-label="Title" className="h-auto border-0 bg-transparent px-0 font-display text-4xl" value={draft.title ?? ""} placeholder="Article title" onChange={(event) => update({ title: event.target.value })} required />
            <Input id="subtitle" aria-label="Subtitle" className="mt-2 h-auto border-0 bg-transparent px-0 text-lg" value={draft.subtitle ?? ""} placeholder="Subtitle" onChange={(event) => update({ subtitle: event.target.value })} />
            <Textarea id="excerpt" aria-label="Excerpt" className="mt-3 border-0 bg-transparent px-0" value={draft.excerpt ?? ""} maxLength={500} placeholder="A concise summary of your article…" onChange={(event) => update({ excerpt: event.target.value })} />
            <div className="mt-3 flex flex-wrap gap-2 border-y border-line py-2" role="toolbar" aria-label="Formatting">
              <button type="button" className="rounded-lg px-2 py-1 text-sm hover:bg-paper" onClick={() => format("**", "**")}>Bold</button>
              <button type="button" className="rounded-lg px-2 py-1 text-sm italic hover:bg-paper" onClick={() => format("*", "*")}>Italic</button>
              <button type="button" className="rounded-lg px-2 py-1 text-sm hover:bg-paper" onClick={() => format("\n## ", "")}>Heading</button>
              <button type="button" className="rounded-lg px-2 py-1 text-sm hover:bg-paper" onClick={() => format("\n- ", "")}>List</button>
              <button type="button" className="rounded-lg px-2 py-1 text-sm hover:bg-paper" onClick={() => format("[", "](https://)")}>Link</button>
            </div>
            <Textarea ref={contentRef} id="content" aria-label="Content" className="mt-3 min-h-80 border-0 bg-transparent px-0 font-serif text-lg" value={draft.content ?? ""} placeholder="Start writing…" onChange={(event) => update({ content: event.target.value })} />
            <p className="text-xs text-ink-soft">Stored as plain text. Each save of the title, excerpt, or content keeps a numbered revision.</p>
          </div>
          <aside className="grid gap-4 rounded-[2rem] border border-line bg-paper-raised p-5">
            <h3 className="font-display text-2xl">Article Settings</h3>
          {isNew ? (
            <Field label="Publication" htmlFor="publication" hint="Leave empty for an independent article. Readers who are publication members must choose a publication.">
              <Select id="publication" value={selectedPublication ?? ""} onChange={(event) => update({ publication_id: event.target.value || null })}>
                <option value="">Independent</option>
                {publications.data?.items.filter((item) => item.membership_status === "active").map((item) => (
                  <option key={item.id} value={item.id}>{item.name} · {item.role}</option>
                ))}
              </Select>
            </Field>
          ) : null}
          <Field label="Category" htmlFor="category">
            <Select id="category" value={draft.category?.id ?? ""} onChange={(event) => {
              const found = categoryOptions.find((item) => item.id === event.target.value)
              update({ category: found ? { id: found.id, name: found.label, slug: "", description: null } : null })
            }}>
              <option value="">None</option>
              {categoryOptions.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
            </Select>
          </Field>
          <fieldset>
            <legend className="text-sm font-medium">Tags</legend>
            <Input className="mt-2" value={tagQuery} onChange={(event) => setTagQuery(event.target.value)} aria-label="Find a tag" placeholder="Filter public tags" />
            <div className="mt-2 flex flex-wrap gap-2">
              {tags.data?.items.filter((tag) => tag.name.toLowerCase().includes(tagQuery.trim().toLowerCase())).map((tag) => {
                const selected = draft.tag_ids?.includes(tag.id)
                return (
                  <button key={tag.id} type="button" className={`rounded-full px-3 py-1 text-sm ${selected ? "bg-brand text-paper-raised" : "border border-line"}`} onClick={() => {
                    const current = draft.tag_ids ?? []
                    update({ tag_ids: selected ? current.filter((item) => item !== tag.id) : [...current, tag.id].slice(0, 20) })
                  }}>{tag.name}</button>
                )
              })}
            </div>
            <p className="mt-2 text-xs text-ink-soft">The public list includes tags already used on a published article. Authors can create another tag. An article can have 20.</p>
            {canOwnList ? (
              <button type="button" className="mt-2 text-sm text-brand" onClick={() => {
                const name = window.prompt("New tag name")
                if (!name) return
                createTag(name).then((tag) => {
                  void queryClient.invalidateQueries({ queryKey: ["tags"] })
                  update({ tag_ids: [...(draft.tag_ids ?? []), tag.id] })
                }).catch((error: unknown) => toast.error(toApiError(error).message))
              }}>Create tag</button>
            ) : null}
          </fieldset>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={draft.allow_comments ?? true} onChange={(event) => update({ allow_comments: event.target.checked })} /> Allow comments</label>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={draft.is_featured ?? false} onChange={(event) => update({ is_featured: event.target.checked })} /> Featured</label>
          <Field label="Meta title" htmlFor="meta-title"><Input id="meta-title" maxLength={70} value={draft.meta_title ?? ""} onChange={(event) => update({ meta_title: event.target.value })} /></Field>
          <Field label="Meta description" htmlFor="meta-description"><Textarea id="meta-description" maxLength={160} value={draft.meta_description ?? ""} onChange={(event) => update({ meta_description: event.target.value })} /></Field>
          <section className="rounded-2xl border border-line p-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="font-medium">Featured image</h3>
                <p className="mt-1 text-xs text-ink-soft">A strong cover helps readers recognize your story.</p>
              </div>
              {image ? <Badge tone="brand">Selected</Badge> : null}
            </div>
            {image ? (
              <img
                src={image}
                alt={draft.featured_image_media?.alt_text || draft.title || "Featured image"}
                className="mt-3 aspect-[16/9] w-full rounded-xl object-cover"
              />
            ) : (
              <div className="mt-3 grid aspect-[16/9] place-items-center rounded-xl bg-gradient-to-br from-brand/20 via-paper to-accent/20 p-5 text-center text-sm text-ink-soft">
                Add a cover image for this article
              </div>
            )}
            {canChangeFeaturedImage ? (
              <>
                <Field label="Image URL" htmlFor="featured-image-url" hint="Use a public HTTPS image link, or upload a file below.">
                  <Input
                    id="featured-image-url"
                    type="url"
                    value={draft.featured_image_media ? "" : draft.featured_image ?? ""}
                    placeholder="https://images.example.com/cover.jpg"
                    onChange={(event) =>
                      update({
                        featured_image: event.target.value || null,
                        featured_image_media: null,
                      })
                    }
                  />
                </Field>
                <label className="mt-3 inline-flex h-10 cursor-pointer items-center rounded-full bg-forest px-4 text-sm font-medium text-white transition hover:bg-brand">
                  Upload image
                  <input
                    className="sr-only"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    aria-label="Upload featured image"
                    onChange={(event) => {
                      const file = event.target.files?.[0]
                      event.currentTarget.value = ""
                      if (!file) return
                      const problem = mediaFileError(file)
                      if (problem) {
                        toast.error(problem)
                        return
                      }
                      setProgress(0)
                      uploadMedia(file, {}, setProgress).then((uploaded) => {
                        update({ featured_image_media: uploaded, featured_image: null })
                        setProgress(null)
                        toast.success("Image uploaded. Save the article to attach it.")
                        void queryClient.invalidateQueries({ queryKey: ["media"] })
                      }).catch((error: unknown) => {
                        setProgress(null)
                        toast.error(toApiError(error).message)
                      })
                    }}
                  />
                </label>
                {progress !== null ? (
                  <p className="mt-2 text-xs text-ink-soft" role="status">
                    Uploading image: {Math.round(progress * 100)}%
                  </p>
                ) : null}
                {media.data?.items.length ? (
                  <div className="mt-4">
                    <p className="text-xs font-medium text-ink-soft">Your media library</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {media.data.items.map((item) => (
                        <button
                          key={item.id}
                          type="button"
                          aria-label={`Use ${item.title || item.original_filename}`}
                          aria-pressed={draft.featured_image_media?.id === item.id}
                          className={`overflow-hidden rounded-xl border-2 ${
                            draft.featured_image_media?.id === item.id
                              ? "border-brand"
                              : "border-line"
                          }`}
                          onClick={() =>
                            update({ featured_image_media: item, featured_image: null })
                          }
                        >
                          <img
                            src={preferredVariant(item.variants, ["thumbnail", "medium"]) || ""}
                            alt={item.alt_text || item.title || item.original_filename}
                            className="h-14 w-14 object-cover"
                          />
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}
                {image ? (
                  <button
                    type="button"
                    className="mt-3 text-sm text-danger hover:underline"
                    onClick={() =>
                      update({ featured_image_media: null, featured_image: null })
                    }
                  >
                    Remove image
                  </button>
                ) : null}
              </>
            ) : (
              <p className="mt-2 text-xs text-ink-soft">
                Only the article author or an administrator can change this image.
              </p>
            )}
          </section>
            <div>
              <p className="text-sm font-medium">Status</p>
              <p className="mt-2">{post ? <Badge tone={statusTone(post.status)}>{post.status}</Badge> : <Badge>Draft</Badge>}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {post && canUnpublishArticle(post.publication_id, publicationRole, post.status) ? <Button type="button" size="sm" variant="secondary" onClick={() => act(() => unpublishPost(id!), "Returned to draft.", "Unpublish this article? It leaves public listings and returns to draft.")}>Unpublish</Button> : null}
                {post && post.status !== "archived" ? <Button type="button" size="sm" variant="secondary" onClick={() => act(() => archivePost(id!), "Archived.", "Archive this article? It will no longer be public, and the API does not restore archived articles.")}>Archive</Button> : null}
                {post ? <Button type="button" size="sm" variant="danger" onClick={() => { if (window.confirm("Soft-delete this article? It disappears from public and editorial listings.")) deletePost(id!).then(() => navigate("/workspace/articles")).catch((error: unknown) => toast.error(toApiError(error).message)) }}>Delete</Button> : null}
              </div>
            </div>
            {!isNew ? <Field label="Slug" htmlFor="slug" hint="Lowercase letters, numbers, and hyphens. mine and admin are reserved."><Input id="slug" value={draft.slug ?? ""} onChange={(event) => update({ slug: event.target.value })} /></Field> : null}
          </aside>
        </div>
      )}
      {post?.publication_id ? (
        <section className="rounded-3xl border border-line p-4">
          <h3 className="font-display text-2xl">Editorial actions</h3>
          <div className="mt-3 flex flex-wrap gap-2">
            {canSubmitOwnArticle(isArticleAuthor, post.editorial_status) ? <Button type="button" onClick={() => act(() => submitPost(post.id), "Submitted.", "Submit this article to the publication editors?")}>Submit for review</Button> : null}
            {canStartReview(publicationRole, post.editorial_status) ? <Button type="button" onClick={() => act(() => startReview(post.id), "Review started.", "Start review of this submission?")}>Start review</Button> : null}
            {canDecideReview(publicationRole, post.editorial_status) ? (
              <>
                <Input className="max-w-sm" maxLength={1000} value={reason} onChange={(event) => setReason(event.target.value)} placeholder="Feedback for the author (required)" aria-label="Feedback for the author" />
                <Button type="button" variant="secondary" onClick={() => act(() => requestChanges(post.id, reason), "Changes requested.", "Send this change request to the author?")}>Request changes</Button>
                <Button type="button" variant="danger" onClick={() => act(() => rejectPost(post.id, reason), "Article rejected.", "Reject this article and send the author your feedback?")}>Reject</Button>
                <Button type="button" onClick={() => act(() => approvePost(post.id), "Approved.", "Approve this article for publication?")}>Approve</Button>
              </>
            ) : null}
          </div>
          <p className="mt-2 text-sm text-ink-soft">
            {membership.data?.requires_review
              ? "This publication requires review. An owner or editor publishes an article after it is approved."
              : "Owners and editors can publish. An author can publish their own article when review is off. Contributors submit drafts."}
          </p>
          {events.length > 0 ? (
            <ul className="mt-4 grid gap-2 text-sm">
              {events.map((event) => (
                <li key={event.id} className="rounded-2xl border border-line px-3 py-2">
                  {formatDateTime(event.created_at)} · {event.actor.username} · {event.action.replaceAll("_", " ")}
                  {event.from_status ? ` · ${event.from_status} to ${event.to_status}` : ` · ${event.to_status}`}
                  {event.reason ? ` · ${event.reason}` : ""}
                </li>
              ))}
            </ul>
          ) : null}
        </section>
      ) : null}
      {revisions.data && revisions.data.length > 0 ? (
        <section>
          <h3 className="font-display text-2xl">Revisions</h3>
          <ul className="mt-2 grid gap-2 text-sm">
            {revisions.data.map((revision) => (
              <li key={revision.id} className="rounded-2xl border border-line px-3 py-2">
                #{revision.revision_number} · {revision.title}
                <button type="button" className="ml-3 text-brand" onClick={() => update({ title: revision.title, excerpt: revision.excerpt, content: revision.content })}>Load into editor</button>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {post?.status === "published" ? <Link to={`/articles/${post.slug}`} className="text-sm text-brand">Open public article</Link> : null}
    </form>
  )
}
