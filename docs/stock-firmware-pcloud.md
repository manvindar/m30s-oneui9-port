# Stock firmware images (user-provided, pCloud)

User shared these partition images from the M307F stock AP tar via pCloud public links
(2026-11-06). Not downloaded yet — not needed until a flash/backup step is approved. Link
codes resolve via `https://api.pcloud.com/showpublink?code=<code>` (metadata) or
`getpublinkdownload` for a direct URL.

| File | Size | pCloud code |
|---|---|---|
| system.img | 4,811,637,772 (4.5 GiB) | `XZxu9E5ZhhWMfNrvY3f43xkfRhBO8fMFSNsV` |
| product.img | 243,589,316 (232 MiB) | `XZTxnE5Zo6JghUkGydFfhmpFIV9iAmGJlYdk` |
| vendor.img | 462,840,040 (441 MiB) | `XZ0tnE5ZQQlV0eJqQjF09fjBD8XwsYvo5DV0` |
| recovery(Stock).img | 67,633,152 (65 MiB) | `XZoq9E5ZTaDDLsqGYWbDevkY6Gdj2pJrwpS7` |
| vbmeta.img | 8,656 (8.5 KiB) | `XZCE9E5ZHPXN82KEXJHcakGrIY5jgXniebK7` |

Still missing from a full AP tar: boot.img, cache.img (if present), and the CSC/HOME_CSC/BL/CP
tars. Ask the user if more are coming, or if this is partial on purpose.
