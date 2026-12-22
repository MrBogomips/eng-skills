import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

// The backend is simulated at the network level: the flow runs the real client against this answer.
test('a person finds the requests they sent', async ({ page }) => {
  await page.route('**/api/requests?query=*', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([{ id: 'r-1', email: 'ada@example.com', subject: 'Cannot sign in', status: 'open' }]),
    }),
  )
  await page.goto('/')
  await page.getByRole('searchbox', { name: 'Subject or email address' }).fill('sign in')
  await page.getByRole('button', { name: 'Search' }).click()
  await expect(page.getByRole('list', { name: 'Requests found' })).toContainText('Cannot sign in')

  const scan = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze()
  expect(scan.violations).toEqual([])
})
