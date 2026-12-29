# KrishiNect brand identity — 29 December 2026 IST

Original contour-K mark: cultivation lines meet a branching stem, combining field geometry and agricultural growth. Forest (#142B23), Sprout (#B8D86B), Ivory (#F3F0E5), Canopy (#355744). Existing editorial Georgia/system serif wordmark; no external font or stock logo dependency.

- Use `frontend/src/components/common/BrandLogo.tsx`: light variant on light surfaces, dark variant on Forest/Canopy, mono for one-colour applications; sizes sm/md/lg, symbolOnly for compact use. Preserve aspect ratio; leave approximately one-quarter of symbol width clear space. Accessible label and existing role-appropriate home link.
- `frontend/public/brand/`: symbol/light/dark/mono, three horizontal SVG wordmarks, SVG favicon and 16/32 PNG, 180 Apple and 192/512 app PNG, social SVG/1200x630 PNG. `scripts/generate_brand_assets.py` reproduces original vector and raster derivatives.
- Email: local 64px `backend/app/assets/brand-symbol.png` inline CID with text alternative; no external image fetch. Existing verification/recovery tokens and links unchanged.
- Integrated into public landing, auth, farmer/buyer/admin and mobile shell, marketplace, loading/error, footer, metadata, manifest and README. Final deployment domain must supply absolute canonical Open Graph URL and approved privacy policy.
- Verified valid SVG XML/viewBoxes, raster dimensions, visually inspected 16/32px and social PNG. Mocked SMTP tests: 3 passed, 11 deselected (1.49s); no new live SMTP. Rendered acceptance pending.

Original generated artwork; no external asset dependencies. Public release remains subject to existing release gates.
- favicon.svg: 09692bc7a4ed4555ac4a030b5e719e438655c1ffa0d44fea81778712b1aca421
- logo-dark.svg: e0839d2e4ea72542292e44cd4b9b37a13dac2ab5db37fd32b925d42aff2a6d2a
- logo-light.svg: 2013c2dc57dd2776e24a668623871d77a53223a77a79a25972ba9506ef3b120f
- logo-mono.svg: c4507296ab8ec0ed0b28f0001ff33e24341ee9e98271889509328499fb93a1d8
- social.svg: 87c5247e8a4792286174f588f7733c15c5953d8114a02ca925d130dc048b84c7
- symbol-dark.svg: bafd2ae6e974d1e8dfbda423fe943ee4a63bdc632dd8a3ec71a72287711e550d
- symbol-mono.svg: d279b1099399545f0528b9825bc55c02e713a82fc96d6dfbb91b796eb32ad290
- symbol.svg: 09692bc7a4ed4555ac4a030b5e719e438655c1ffa0d44fea81778712b1aca421
- apple-touch-icon.png: 3f249336968e65f4ab2198fdd89298be064231e0a51265983a7ae72ae70fefdd
- favicon-16.png: c87af1a360be6a096736819c63940682ed519c2332789500b3a650c2cd8aa9df
- favicon-32.png: d4e00665dd4c518c02ee6cf9c838eb807801eea207259d328c5ebff0d18b627c
- icon-192.png: e0257aa4d83218d15a680c7a07427d91e393ccc0738b7f5f20ada4f4a680f6fa
- icon-512.png: 83593197de19bd6286bc28ea9e1cefd587028edbbbe6513e065ccc86307c425b
- social.png: d56fd5ea9ad15dfdc4fa668a32f6551f5d2f7685f776a2fb3c7cf4132e0f0826
- brand-symbol.png: 18575c6d9f58d1496d4249e1b43de40d46c4612d41da5107bb391f6bcf9d4153

Privacy policy follow-up (29 Dec 2026 IST): the previously missing policy content is now implemented at /privacy with footer/authentication links. Final public absolute URL, owner acceptance and public artifact rights remain separate gates.
