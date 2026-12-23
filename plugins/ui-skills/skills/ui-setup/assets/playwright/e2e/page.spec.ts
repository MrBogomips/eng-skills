import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

test('the application starts and its first page passes the accessibility scan', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  const scan = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze()
  expect(scan.violations).toEqual([])
})
