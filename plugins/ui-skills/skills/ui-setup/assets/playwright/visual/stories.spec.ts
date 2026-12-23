import { expect, test, type Page } from '@playwright/test'
import { loadSettings } from '../../.ui-skills/scripts/lib/project.mjs'
import { existingReferences, visualContext, visualStories } from '../../.ui-skills/scripts/lib/visual.mjs'

// Every kit story and every story tagged as a key page, compared with its reference in ui/visual/.
// Stories without a reference are left out here and reported as not run by the visual check.
const root = process.cwd()
const ctx = visualContext(loadSettings(root))
const writing = process.env.UI_VISUAL_REFERENCES === 'write'
const references = new Set(existingReferences(root, ctx))
const stories = visualStories(root, ctx).filter((s) => writing || references.has(s.reference))

/** Waits until the story has rendered and its play function has ended. */
async function storyFinished(page: Page) {
  await page.waitForFunction(() => {
    const phase = (window as { __STORYBOOK_PREVIEW__?: { currentRender?: { phase?: string } } })
      .__STORYBOOK_PREVIEW__?.currentRender?.phase
    return phase === 'finished' || phase === 'errored' || phase === 'aborted'
  })
  const phase = await page.evaluate(
    () => (window as { __STORYBOOK_PREVIEW__?: { currentRender?: { phase?: string } } }).__STORYBOOK_PREVIEW__?.currentRender?.phase,
  )
  expect(phase, 'the story rendered and its play function passed').toBe('finished')
}

for (const story of stories) {
  test(story.id, async ({ page }) => {
    await page.goto(`/iframe.html?id=${story.id}&viewMode=story`)
    await storyFinished(page)
    await expect(page).toHaveScreenshot(story.reference, { fullPage: true, animations: 'disabled', caret: 'hide' })
  })
}
