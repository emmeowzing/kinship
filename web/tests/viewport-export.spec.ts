import { expect, test } from '@playwright/test';
import { readFile } from 'node:fs/promises';

test('tree downloads a bounded PNG with the visible plot and relationship card', async ({ page, isMobile }) => {
  await page.goto('/#view=tree&person=tree-proband&scope=nearby&details=0');
  const plot = page.getByTestId('tree-map');
  await expect(plot).toHaveClass(/js-plotly-plot/);
  await page.getByRole('button', { name: 'Browse relationships' }).click();
  const popup = page.getByRole('region', { name: 'Relationship details' });
  const picker = popup.getByRole('combobox', { name: 'Choose a relationship' });
  await picker.selectOption({ index: 1 });
  await expect(popup).toBeInViewport();
  const exportButton = page.getByRole('button', { name: 'Download PNG' });
  await expect(exportButton).toBeEnabled();

  // A test-only fill: the PNG must paint the live popup rather than flatten to Plotly alone.
  await popup.evaluate(node => { node.style.background = 'rgb(3, 165, 123)'; });
  // Leave the exact current scroll position and open popup intact during the click.
  const promise = page.waitForEvent('download');
  await exportButton.evaluate(button => (button as HTMLButtonElement).click());
  const download = await promise;
  expect(download.suggestedFilename()).toBe('kinship-tree.png');
  expect(await download.failure()).toBeNull();
  const buffer = await readFile((await download.path())!);
  expect(buffer.subarray(0, 8).toString('hex')).toBe('89504e470d0a1a0a');
  expect(buffer.length).toBeGreaterThan(10_000);
  const width = buffer.readUInt32BE(16);
  const height = buffer.readUInt32BE(20);
  const viewport = page.viewportSize()!;
  expect(width).toBeGreaterThan(isMobile ? 400 : 900);
  expect(height).toBeGreaterThan(100);
  expect(width).toBeLessThanOrEqual(Math.min(1920, Math.ceil(viewport.width * 1.5)));
  expect(height).toBeLessThanOrEqual(Math.min(1920, Math.ceil(viewport.height * 1.5)));
  expect(width * height).toBeLessThanOrEqual(2_400_000);
  const pixels = await page.evaluate(async encoded => {
    const image = new Image();
    image.src = `data:image/png;base64,${encoded}`;
    await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = image.width;
    canvas.height = image.height;
    const context = canvas.getContext('2d')!;
    context.drawImage(image, 0, 0);
    const rgb = context.getImageData(0, 0, canvas.width, canvas.height).data;
    let popupPixels = 0;
    for (let i = 0; i < rgb.length; i += 4) {
      if (rgb[i] === 3 && rgb[i + 1] === 165 && rgb[i + 2] === 123) popupPixels++;
    }
    return popupPixels;
  }, buffer.toString('base64'));
  expect(pixels).toBeGreaterThan(30);
});
