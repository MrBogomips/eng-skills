import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

// The backend is simulated at the network level: the flow runs the real client against these answers.
async function answerRequests(page: Page, status: number, body: unknown) {
  await page.route('**/api/requests', (route) =>
    route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) }),
  )
}

async function send(page: Page) {
  await page.goto('/')
  await page.getByRole('textbox', { name: 'Email address' }).fill('ada@example.com')
  await page.getByRole('textbox', { name: 'Subject' }).fill('Cannot sign in')
  await page.getByRole('button', { name: 'Send request' }).click()
}

async function expectNoAccessibilityViolations(page: Page) {
  const scan = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze()
  expect(scan.violations).toEqual([])
}

test('a person sends a support request', async ({ page }) => {
  await answerRequests(page, 201, { id: 'r-1', email: 'ada@example.com', subject: 'Cannot sign in', status: 'open' })
  await send(page)
  await expect(page.getByRole('status')).toContainText('Request sent')
  await expectNoAccessibilityViolations(page)
})

test('the person is told when the service is not available', async ({ page }) => {
  await answerRequests(page, 503, { code: 'REQUESTS_UNAVAILABLE' })
  await send(page)
  await expect(page.getByRole('alert')).toContainText('The service is not available')
  await expect(page.getByRole('textbox', { name: 'Subject' })).toHaveValue('Cannot sign in')
  await expectNoAccessibilityViolations(page)
})
