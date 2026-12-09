import { archive, assets, publicRoutes } from '../tests/public-endpoints/inventory.ts';

console.log(JSON.stringify({
  revision: archive.revision,
  routes: publicRoutes.map(({ kind, href }) => ({ kind, href })),
  assets,
}, null, 2));
