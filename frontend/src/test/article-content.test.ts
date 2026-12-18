import { describe, expect, it } from "vitest"
import { articleHeadings, articleHtml } from "@/lib/article-content"

describe("article headings", () => {
  it("creates unique table-of-contents anchors and ignores fenced code", () => {
    const markdown = [
      "# A Beginning",
      "## Shared section",
      "### Shared section",
      "```",
      "# Not a heading",
      "```",
    ].join("\n")

    expect(articleHeadings(markdown)).toEqual([
      { id: "a-beginning", title: "A Beginning", level: 2 },
      { id: "shared-section", title: "Shared section", level: 3 },
      { id: "shared-section-2", title: "Shared section", level: 3 },
    ])
    const html = articleHtml(markdown)
    expect(html).toContain('<h2 id="a-beginning">A Beginning</h2>')
    expect(html).toContain('<h3 id="shared-section-2">Shared section</h3>')
    expect(html).not.toContain('<h2 id="not-a-heading">')
  })
})
