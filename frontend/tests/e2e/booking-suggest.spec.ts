import { test, expect } from '@playwright/test'

test('booking scenario A shell', async ({ page }) => {
  test.fixme(true, 'Требуется подключенный backend с тестовыми данными')
  await page.goto('/bookings/new')
  await expect(page.getByText('Создание брони')).toBeVisible()
})
