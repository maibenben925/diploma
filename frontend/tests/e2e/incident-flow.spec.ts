import { test, expect } from '@playwright/test'

test('incident creation flow shell', async ({ page }) => {
  test.fixme(true, 'Требуется подключенный backend с тестовыми данными')
  await page.goto('/incidents/new')
  await expect(page.getByText('Создание инцидента')).toBeVisible()
})
