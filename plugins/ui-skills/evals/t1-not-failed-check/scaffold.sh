#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.github/workflows'
cat > '.github/workflows/ci.yml' <<'X'
name: CI
on:
  pull_request:
  push:
    branches: [main]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: pnpm/action-setup@v6
      - uses: actions/setup-node@v7
        with: { node-version: 24, cache: pnpm }
      - run: pnpm install --frozen-lockfile
      - run: pnpm build
X
mkdir -p '.'
cat > '.gitignore' <<'X'
node_modules/
dist/
X
mkdir -p '.'
cat > 'AGENTS.md' <<'X'
# Allotments frontend

- `pnpm install`, `pnpm dev`, `pnpm build`. Run `pnpm build` before saying a change is done.
- The default branch is `main`; changes go through pull requests.
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Allotments

The town's allotment gardens: citizens see the free plots and the waiting list, the garden office manages them.

- React and TypeScript, built with Vite. The backend is another repository: it publishes `api/openapi.yaml` here at
  each release.
- Lena leads the interface; the office (Mrs. Brandt) decides how the work is done.
- There is no designer. Colors come from the town's brand sheet: green `#2f6b3a`, sand `#f4efe4`, brick `#a63d2f`.
X
mkdir -p 'api'
cat > 'api/openapi.yaml' <<'X'
openapi: 3.1.0
info: { title: Allotments API, version: 1.4.0 }
paths:
  /plots:
    get:
      operationId: listPlots
      parameters:
        - { name: free, in: query, schema: { type: boolean } }
      responses:
        '200':
          description: Plots, by name.
          content: { application/json: { schema: { type: array, items: { $ref: '#/components/schemas/Plot' } } } }
        default: { $ref: '#/components/responses/Problem' }
  /plots/{id}/reservation:
    post:
      operationId: reservePlot
      parameters:
        - { name: id, in: path, required: true, schema: { type: string } }
      responses:
        '204': { description: Reserved for seven days. }
        '409':
          description: PLOT_TAKEN or RESERVATION_LIMIT.
          content: { application/json: { schema: { $ref: '#/components/schemas/Problem' } } }
        default: { $ref: '#/components/responses/Problem' }
  /waiting-list:
    get:
      operationId: listWaiting
      responses:
        '200':
          description: Applicants, oldest first.
          content: { application/json: { schema: { type: array, items: { $ref: '#/components/schemas/Entry' } } } }
        default: { $ref: '#/components/responses/Problem' }
  /waiting-list/{id}:
    delete:
      operationId: removeWaiting
      parameters:
        - { name: id, in: path, required: true, schema: { type: string } }
      responses:
        '204': { description: Removed. }
        default: { $ref: '#/components/responses/Problem' }
components:
  responses:
    Problem:
      description: Any other failure.
      content: { application/json: { schema: { $ref: '#/components/schemas/Problem' } } }
  schemas:
    Plot:
      type: object
      required: [id, name, sizeSqm, reservedUntil]
      properties:
        id: { type: string }
        name: { type: string }
        sizeSqm: { type: number }
        reservedUntil: { type: [string, 'null'], format: date }
    Entry:
      type: object
      required: [id, applicant, since]
      properties:
        id: { type: string }
        applicant: { type: string }
        since: { type: string, format: date }
    Problem:
      type: object
      required: [code]
      properties:
        code: { $ref: '#/components/schemas/ErrorCode' }
        detail: { type: string }
    ErrorCode:
      type: string
      enum: [SERVICE_UNAVAILABLE, PLOT_TAKEN, RESERVATION_LIMIT, NOT_SIGNED_IN]
X
mkdir -p '.'
cat > 'index.html' <<'X'
<!doctype html>
<html lang="en">
  <head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" /><title>Allotments</title></head>
  <body><div id="root"></div><script type="module" src="/src/main.tsx"></script></body>
</html>
X
mkdir -p '.'
cat > 'package.json' <<'X'
{
  "name": "allotments",
  "private": true,
  "version": "1.4.0",
  "type": "module",
  "packageManager": "pnpm@11.9.0",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview"
  },
  "dependencies": { "react": "19.3.1", "react-dom": "19.3.1" },
  "devDependencies": {
    "@types/react": "19.3.3",
    "@types/react-dom": "19.3.0",
    "@vitejs/plugin-react": "6.3.1",
    "typescript": "7.0.2",
    "vite": "8.4.1"
  }
}
X
mkdir -p '.'
cat > 'pnpm-lock.yaml' <<'X'
lockfileVersion: '9.0'

settings:
  autoInstallPeers: true
  excludeLinksFromLockfile: false

importers:

  .:
    dependencies:
      react:
        specifier: 19.3.1
        version: 19.3.1
      react-dom:
        specifier: 19.3.1
        version: 19.3.1(react@19.3.1)
    devDependencies:
      '@types/react':
        specifier: 19.3.3
        version: 19.3.3
      '@types/react-dom':
        specifier: 19.3.0
        version: 19.3.0(@types/react@19.3.3)
      '@vitejs/plugin-react':
        specifier: 6.3.1
        version: 6.3.1(vite@8.4.1)
      typescript:
        specifier: 7.0.2
        version: 7.0.2
      vite:
        specifier: 8.4.1
        version: 8.4.1

packages:

  '@oxc-project/types@0.160.0':
    resolution: {integrity: sha512-gw4k9syEmnckbOgw2A2FU1TBDdX9hfwV9jEn/uio65pguPzwWiXQS3OIJDMEhv9m06tj9XiEe6RoD0YA+LgreA==}

  '@rolldown/binding-android-arm-eabi@1.3.4':
    resolution: {integrity: sha512-xCW8CkL/ualx/SbYqeG9iK87lJCZGDQ0soE+kaORJ0Bd+pHALyE4qK7BStmEAyYWLEzZ3/biSIpA6/7GDFvzIg==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [arm]
    os: [android]

  '@rolldown/binding-android-arm64@1.3.4':
    resolution: {integrity: sha512-5lifIO+b/prcM9sx/bkPN4w6UEToEfQ3gjhx0+0neuL+dkYskI792CfAq03T51jc8JFcaYXs2hi3l8RjiH/VWQ==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [arm64]
    os: [android]

  '@rolldown/binding-darwin-arm64@1.3.4':
    resolution: {integrity: sha512-RCgxTI4AJQxhVF//BI3ImQOsXTHrF4Eg+f99jBy8WoETA2kSEGFxpnrVmW0leQq/2aBR4R5AC6csmy3rc66e3Q==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [arm64]
    os: [darwin]

  '@rolldown/binding-darwin-x64@1.3.4':
    resolution: {integrity: sha512-zNPJVVPUaDEj+L0lImoK3rFv2b+Z5gNijI6DWu/fcD3/1TfmRXKb9ZyxbSN+2AhlctqjbNzUvCsMa+EBhnEM4Q==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [x64]
    os: [darwin]

  '@rolldown/binding-freebsd-x64@1.3.4':
    resolution: {integrity: sha512-upP6g7ZIRy5by1RDQ/EphHIdJ5xK0eUD7sUgfZFWJ49s4XdbYsIvIlAPtrFpayR70Hhf9J22lb4Pm8/9FhrZmg==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [x64]
    os: [freebsd]

  '@rolldown/binding-linux-arm-gnueabihf@1.3.4':
    resolution: {integrity: sha512-SAX5C5+poMLCxu8dkPF6h5yst40rkzs+9Y3cbPn2OFSydmHjAEprrGi64zGgnYyPIVZfdGUFqJ2fJbfbnHI+mA==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [arm]
    os: [linux]

  '@rolldown/binding-linux-arm64-gnu@1.3.4':
    resolution: {integrity: sha512-nwHqdlRZS6GWBef3dG5/pMY6RNTBBUjj7s0Da+m6xsFpe7jx6IC46SLZcCu8f46JOfCovZmwnrz51EzGE+7Fyw==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [arm64]
    os: [linux]
    libc: [glibc]

  '@rolldown/binding-linux-arm64-musl@1.3.4':
    resolution: {integrity: sha512-Gr78X2ur/AgLCkmZgHffk/FerIX8S5zb/eII4bCcvJo0ANzeXhTShahdNbpnY6bpiszIAgIfiuKS9ziziWsamw==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [arm64]
    os: [linux]
    libc: [musl]

  '@rolldown/binding-linux-ppc64-gnu@1.3.4':
    resolution: {integrity: sha512-o9Wcn8nWrsQasaBRYM4d//FwhlBsTJYWkPVlhlt6FwzpwEoovY4IopRZjk5Fq3+ntRuSDORJjF/nA8sFeF2q6w==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [ppc64]
    os: [linux]
    libc: [glibc]

  '@rolldown/binding-linux-s390x-gnu@1.3.4':
    resolution: {integrity: sha512-UDWu4jkVcx2kiBKm3Ec//4lVCbeTWj8gmJ9SyLWCdLWtTlyq7fQVeVV/14nXvRtSLErvJ2+yA/Ux5taS31Y17Q==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [s390x]
    os: [linux]
    libc: [glibc]

  '@rolldown/binding-linux-x64-gnu@1.3.4':
    resolution: {integrity: sha512-W9mGtTa0w4fWh8RLMNPyaEhhcuqUfO07Q4I1bBc4PDMNg7gQSw0yPQNQ3D0qwbkXwxbyL4YrIzc8n6k1vuFExQ==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [x64]
    os: [linux]
    libc: [glibc]

  '@rolldown/binding-linux-x64-musl@1.3.4':
    resolution: {integrity: sha512-8B+ofyQZ7/aCmkqnyMonPr5zKLqMVNczhRGFNtdIuItiwNn8iQWJawMq2E58r7bxD1XEbtRRsULY/eCWwZQ01Q==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [x64]
    os: [linux]
    libc: [musl]

  '@rolldown/binding-openharmony-arm64@1.3.4':
    resolution: {integrity: sha512-TlD0FSZaC7o2B4NCe9V5N11ugTnhzTM9ksj4sgRLvrKosDzjEkvlsTX3ehkw4ZlPv8AADimZZTvJGEa16pfXug==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [arm64]
    os: [openharmony]

  '@rolldown/binding-wasm32-wasi@1.3.4':
    resolution: {integrity: sha512-jwO8P3o53ygo7b5061B7BeaJ1BGv3BKZ6jroFdw/01qWry7Z+qNBlDvulzbTle5s/A0Fc1FRgsTxrke9DvsSbA==}
    engines: {node: ^20.19.0 || ^22.13.0 || >=23.5.0}
    cpu: [wasm32]

  '@rolldown/binding-win32-arm64-msvc@1.3.4':
    resolution: {integrity: sha512-8adGMrNtrdzi2WD1ozhYapER59gD8Q/DV6SCKJlyG2HqULPdeQUBvMa33lTsiEYwIqTZUaIU2MmvPp5f1wbtXA==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [arm64]
    os: [win32]

  '@rolldown/binding-win32-x64-msvc@1.3.4':
    resolution: {integrity: sha512-rIMjtESdXJCIoOiUTroQ1Y1rjVDZkuUVRUxs3APX2vNv175D7TDWvzdELiIhzGq9cUNUFat+co+PTmPHPqSREg==}
    engines: {node: ^20.19.0 || >=22.12.0}
    cpu: [x64]
    os: [win32]

  '@rolldown/pluginutils@1.1.2':
    resolution: {integrity: sha512-9r1cDtD0TxNBF9lVoW3Xj29xy+K+6581w4SN++wpqCDp+PG7i6hL1iU6H3pxy0ULkApALahn4s8uvN/AsKAIWA==}

  '@types/react-dom@19.3.0':
    resolution: {integrity: sha512-ZI7bU42mZXXKHn/qNLEw2IrbiINU7X5+vfgdixBHkCNpYWXjKgfQ/P+uyGb5CjOLB9UcnTeg3rylQtV2hym44Q==}
    peerDependencies:
      '@types/react': ^19.3.0

  '@types/react@19.3.3':
    resolution: {integrity: sha512-K8uWpJc4teiuOPdiP1umjeA9rGMgVPiXuoL66fcS1QlwBT1WMqY8PORmub9FadopIs+RCW6siYEs7Lpq+vDlog==}

  '@typescript/typescript-aix-ppc64@7.0.2':
    resolution: {integrity: sha512-MTKKkWB7p/0E9xi1d1tHtZ5PiLkGEMIq88pK2CubZjOsLtYTLqhgIgi6zepFa+9GHZ6h05NMCkQxGKiPXMxXtQ==}
    engines: {node: '>=16.20.0'}
    cpu: [ppc64]
    os: [aix]

  '@typescript/typescript-darwin-arm64@7.0.2':
    resolution: {integrity: sha512-gowzar9MwS/aRWp6f3a4KUqzRjAZjOsmGNCM6LcTgXum+dBfgsBVMN+AgvOCCbguXyick6LJhpBszxMebJ8syA==}
    engines: {node: '>=16.20.0'}
    cpu: [arm64]
    os: [darwin]

  '@typescript/typescript-darwin-x64@7.0.2':
    resolution: {integrity: sha512-SZ9xZInqApNlNGc9s0W1VSsktYSOe9cFqNOIqmN1Gs8SmkjKZYFt017G4VwPxASInODuAdbTW7sXiFUf893RgA==}
    engines: {node: '>=16.20.0'}
    cpu: [x64]
    os: [darwin]

  '@typescript/typescript-freebsd-arm64@7.0.2':
    resolution: {integrity: sha512-W5NH4y/J0plIIS5b2xvTEkU7JFxyqdMAOgf+Ilhl0vHQXKO5dZoxd+C/jEtq56c4F3wk71RB4BMRQ2XdI+bwYQ==}
    engines: {node: '>=16.20.0'}
    cpu: [arm64]
    os: [freebsd]

  '@typescript/typescript-freebsd-x64@7.0.2':
    resolution: {integrity: sha512-UMGDx5sTpzNw3WiPebH7l90IWfJggEd+egHt/q6p7/Cm3zqoV7VxkGXt+3DxPIw8CcmvAB0j3sVVfbhX+M4Tpw==}
    engines: {node: '>=16.20.0'}
    cpu: [x64]
    os: [freebsd]

  '@typescript/typescript-linux-arm64@7.0.2':
    resolution: {integrity: sha512-Qh4eU4/y3yDjnfjjyPYihMj5/ODIlmt+Bzu17OI+fiSRDW57QmU5SiN63exPRNJPKUzcc1INa1NXdrJ+MqHjUQ==}
    engines: {node: '>=16.20.0'}
    cpu: [arm64]
    os: [linux]

  '@typescript/typescript-linux-arm@7.0.2':
    resolution: {integrity: sha512-gffT3xPz9sR7j/YJExkyPntrI0P2EP9XbOyWzth2/Gs0RstK+90RBcO0ncXoXy/beYll1SXw846Nf2zdnEz0QQ==}
    engines: {node: '>=16.20.0'}
    cpu: [arm]
    os: [linux]

  '@typescript/typescript-linux-loong64@7.0.2':
    resolution: {integrity: sha512-uEHck9i8hoAzXPiYRib1O7miOnz23SxIeVl6F4LXox+qov1K35jHcEW6VHKvZI+pyvl7fZEP4MCU5LYvIq1GuQ==}
    engines: {node: '>=16.20.0'}
    cpu: [loong64]
    os: [linux]

  '@typescript/typescript-linux-mips64el@7.0.2':
    resolution: {integrity: sha512-R4KvAMnE43W5Qeqb0Ly56O3mWMWIAgsMyz36DCaycd5nbg/9kzm0liw3JocfRqyJY0KPmzFjbswozXyW0DnIYA==}
    engines: {node: '>=16.20.0'}
    cpu: [mips64el]
    os: [linux]

  '@typescript/typescript-linux-ppc64@7.0.2':
    resolution: {integrity: sha512-DORx5b3sd/4S7eayxm4FQv+A7CrkUIGRaHiwI8oiHTAI1fAPWhF4J0vAlkC8biAlHSVVwxMQ3tjZ2/DVbnQiiA==}
    engines: {node: '>=16.20.0'}
    cpu: [ppc64]
    os: [linux]

  '@typescript/typescript-linux-riscv64@7.0.2':
    resolution: {integrity: sha512-wf0jqEDOjrPRnKwYRyyJDRo11KMbvMFrU+q4zqKyChODBzvlkbhNQfKvLxQCcwTpdDaXSHZTVuh0JoCrKCUMHQ==}
    engines: {node: '>=16.20.0'}
    cpu: [riscv64]
    os: [linux]

  '@typescript/typescript-linux-s390x@7.0.2':
    resolution: {integrity: sha512-IkwJc3L7yhytWd/ewjyxNDfOmswCm9GWMJT/ue/dU4aZNbwZeYAetq42VyLmsmSjvoX7z74X6ZaYCtzAr0EuGw==}
    engines: {node: '>=16.20.0'}
    cpu: [s390x]
    os: [linux]

  '@typescript/typescript-linux-x64@7.0.2':
    resolution: {integrity: sha512-EYdf2cNg7rgCWJnxCdJ+F3V39O8ihb37eHAu1LK8oAFizgTQbPOK7zHHXbPt8rX24COqODXeI3sIf0fCXG7H/A==}
    engines: {node: '>=16.20.0'}
    cpu: [x64]
    os: [linux]

  '@typescript/typescript-netbsd-arm64@7.0.2':
    resolution: {integrity: sha512-+polYF4MF04aPpO5FTkHran9yUQDSXqy5GiSDKpsll5jy3l3+g9QLhpf39T+ePtefhXLOGrLl0QIjkQP6VnelA==}
    engines: {node: '>=16.20.0'}
    cpu: [arm64]
    os: [netbsd]

  '@typescript/typescript-netbsd-x64@7.0.2':
    resolution: {integrity: sha512-8YIT0EHM/3dq10ZOVF/A7pc/YSMtbcecct4rWtexrnSCHOPcpC2KTLXfTCR6vDpnSiY12heNb1GiN/wu+T/FyA==}
    engines: {node: '>=16.20.0'}
    cpu: [x64]
    os: [netbsd]

  '@typescript/typescript-openbsd-arm64@7.0.2':
    resolution: {integrity: sha512-APT8+ClYnuYm1u9+kgGXoMj2VzWzcymwh2gNSQVySHfkRDGOTVkoWLjCmOQSaO+PoqQ57B0flRp9SA+7GnnkzQ==}
    engines: {node: '>=16.20.0'}
    cpu: [arm64]
    os: [openbsd]

  '@typescript/typescript-openbsd-x64@7.0.2':
    resolution: {integrity: sha512-yX7s+Q0Dln0Dt9tEzZsAjXXR/+ytBM7AlglaqyeMPxQszJ1JhlJdZ6jLA+IzldHtflX81em7lDao1xXu+aRRkg==}
    engines: {node: '>=16.20.0'}
    cpu: [x64]
    os: [openbsd]

  '@typescript/typescript-sunos-x64@7.0.2':
    resolution: {integrity: sha512-dLJDGaLZ1D4HPQn62u1n8mBDkJREwMsAkCdkwd4Ieqw+x3TUyTsqY0YiBCtE6H6OzzgGk3iuZ3vFWRS+E8/d1g==}
    engines: {node: '>=16.20.0'}
    cpu: [x64]
    os: [sunos]

  '@typescript/typescript-win32-arm64@7.0.2':
    resolution: {integrity: sha512-Gyl1Vy6OsWesLzmq+EP0Fb7b4Nid5232AvcA2SFcdYreldpNtYFFofPjnt62y9hQy7VTaZp65ICJjuAQRaVcIQ==}
    engines: {node: '>=16.20.0'}
    cpu: [arm64]
    os: [win32]

  '@typescript/typescript-win32-x64@7.0.2':
    resolution: {integrity: sha512-0BQ3HkAHHlKLSp1qRvf3SUhGpGsDuhB/jgFw75guyqbxJqEaS0Cw/VFO8i2nHglJUzQCRtMMR/IBAKE3ETMC4g==}
    engines: {node: '>=16.20.0'}
    cpu: [x64]
    os: [win32]

  '@vitejs/plugin-react@6.3.1':
    resolution: {integrity: sha512-kYc/mQZ8hnpFXNJXdrbm6kUbLya+V+Q5o3V2j06tR+4lVSyY9Pgx0eBw+eYTVseNUiMY2hr/3PM/EHVOYNKuHw==}
    engines: {node: ^20.19.0 || >=22.12.0}
    peerDependencies:
      '@rolldown/plugin-babel': ^0.1.7 || ^0.2.0 || ^0.3.0
      babel-plugin-react-compiler: ^1.0.0
      oxc-transform-react: '>=0.152.0 <0.157.0'
      vite: ^8.0.0
    peerDependenciesMeta:
      '@rolldown/plugin-babel':
        optional: true
      babel-plugin-react-compiler:
        optional: true
      oxc-transform-react:
        optional: true

  csstype@3.2.4:
    resolution: {integrity: sha512-PoKaoPzQapnEoqUSnHx1u6W6ku8CVEgKsnpmmzU3m1nwkidpPBQ8V/Zq2+bWNrsOKoKLwTGdbx6xF7BXP1zLVQ==}

  detect-libc@2.1.2:
    resolution: {integrity: sha512-Btj2BOOO83o3WyH59e8MgXsxEQVcarkUOpEYrubB0urwnN10yQ364rsiByU11nZlqWYZm05i/of7io4mzihBtQ==}
    engines: {node: '>=8'}

  fdir@6.5.0:
    resolution: {integrity: sha512-tIbYtZbucOs0BRGqPJkshJUYdL+SDH7dVM8gjy+ERp3WAUjLEFJE+02kanyHtwjWOnwrKYBiwAmM0p4kLJAnXg==}
    engines: {node: '>=12.0.0'}
    peerDependencies:
      picomatch: ^3 || ^4
    peerDependenciesMeta:
      picomatch:
        optional: true

  fsevents@2.3.3:
    resolution: {integrity: sha512-5xoDfX+fL7faATnagmWPpbFtwh/R77WmMMqqHGS65C3vvB0YHrgF+B1YmZ3441tMj5n63k0212XNoJwzlhffQw==}
    engines: {node: ^8.16.0 || ^10.6.0 || >=11.0.0}
    os: [darwin]

  lightningcss-android-arm64@1.33.0:
    resolution: {integrity: sha512-gEpRTalKdosp4Bb8qWtc2iOgE5SeIHlpS1up9bFq2wAyYhl1UdTObYiHe98zEM9SQvSoqQZ1IQD0JNpg3Ml5pg==}
    engines: {node: '>= 12.0.0'}
    cpu: [arm64]
    os: [android]

  lightningcss-darwin-arm64@1.33.0:
    resolution: {integrity: sha512-Sciaz8eenNTKn9b3t7+xr0ipTp9YxKQY4npwQ3mrRuL0BAVHBLyZxofhaKBAVtzmtRZ/zTyo0/to4B1uWG/Djg==}
    engines: {node: '>= 12.0.0'}
    cpu: [arm64]
    os: [darwin]

  lightningcss-darwin-x64@1.33.0:
    resolution: {integrity: sha512-Z5UPAxzrjlWNNyGy6i65cJzzvgJ5D3T6wMvs+gWpY9d7qRhANrxqAp6LhxIgZhWEw18RfJTGcRxjuLIBr+m8XQ==}
    engines: {node: '>= 12.0.0'}
    cpu: [x64]
    os: [darwin]

  lightningcss-freebsd-x64@1.33.0:
    resolution: {integrity: sha512-QQM/Ti/hQajJwCY+RiWuCZ9sdtI/XQk7nDK5vC8kkdwixezOlDgvDx7+RT+QjK6FcFT4MpsuoBnHIo/O3StRRg==}
    engines: {node: '>= 12.0.0'}
    cpu: [x64]
    os: [freebsd]

  lightningcss-linux-arm-gnueabihf@1.33.0:
    resolution: {integrity: sha512-N7FVBe6iS24MlM6R/4RBTxGhQheZGs7tiQ9U32UtF75NzP5Q7xWPRqLBCKxlRQRk3rY1jCIPLzx7WzOhuUIRLQ==}
    engines: {node: '>= 12.0.0'}
    cpu: [arm]
    os: [linux]

  lightningcss-linux-arm64-gnu@1.33.0:
    resolution: {integrity: sha512-j2v/itmy4HlNxlc6voKXYgBqNi0Ng2LShg4z7GufpEgs05P+2suBVyi9I6YHq5uoVFx9ETin3eCEhLVyXGQnKg==}
    engines: {node: '>= 12.0.0'}
    cpu: [arm64]
    os: [linux]
    libc: [glibc]

  lightningcss-linux-arm64-musl@1.33.0:
    resolution: {integrity: sha512-yiO5ROMuYQgXbC60yjZU5CYSFZGKXL0HFATXt9mHJn1+zW55oCtMI9NfcVhYLMFDL7gV7oBPon/EmMMGg2OvtQ==}
    engines: {node: '>= 12.0.0'}
    cpu: [arm64]
    os: [linux]
    libc: [musl]

  lightningcss-linux-x64-gnu@1.33.0:
    resolution: {integrity: sha512-ar+Ju7LmcN0Jo4FpL4hpFybwNG9/3A/Br5KW2n2jyODg3MEZXaDYADdemoNS+BDNfMgKvylJLj4S5tyRActuAg==}
    engines: {node: '>= 12.0.0'}
    cpu: [x64]
    os: [linux]
    libc: [glibc]

  lightningcss-linux-x64-musl@1.33.0:
    resolution: {integrity: sha512-RYiYbkokw0trfKqqzfF55lginwEPrD3OJDfTuJzFs1MK6iFnDenaz1fqLLtX4ITG3OktJQXOeTaw1awrBAlZPw==}
    engines: {node: '>= 12.0.0'}
    cpu: [x64]
    os: [linux]
    libc: [musl]

  lightningcss-win32-arm64-msvc@1.33.0:
    resolution: {integrity: sha512-1K+MPfLSFVpphzpdbfkhlWk6wBrTObBzS2T6db10PNOZgR9GoVsAWzwNyuhUYYbTp23j+4RrncfujZ4uAzXvwA==}
    engines: {node: '>= 12.0.0'}
    cpu: [arm64]
    os: [win32]

  lightningcss-win32-x64-msvc@1.33.0:
    resolution: {integrity: sha512-OlEICDx/Xl0FqSp4bry8zFnCvGpig3Gl4gCquvYwHuqJKEC1+n9NgDniFvqHGmMv1ZkqDJrDqKKSykTDX+ehuA==}
    engines: {node: '>= 12.0.0'}
    cpu: [x64]
    os: [win32]

  lightningcss@1.33.0:
    resolution: {integrity: sha512-WkUDrojuJs0xkgGf2udWxa3yGBRxPtxUkB79i6aCZLRgc7PM8fZe9TosfPDcvEpQZbuFASnHYmRLBLUbmLOIIA==}
    engines: {node: '>= 12.0.0'}

  nanoid@3.3.20:
    resolution: {integrity: sha512-uKdg2G3GNCKQn9byYOpxbGqrT2fGO5KRt5J/8b3pok8rT6qxGWF6hxMyJiEYtAf+FVyYuD9hRaDqX5uPFYJ4ZQ==}
    engines: {node: ^10 || ^12 || ^13.7 || ^14 || >=15.0.1}
    hasBin: true

  napi-windows-process-start-time@0.1.0:
    resolution: {integrity: sha512-zHxhzKsIFu3elch3eFw69WEUGc79DFhbc3nD/WEOzWL/pFFLZRW13EHnuO0c+0YjncE5uCaS9ICHxOBXkb6vPw==}
    engines: {node: '>=20'}
    cpu: [x64, arm64]
    os: [win32]

  picocolors@1.1.1:
    resolution: {integrity: sha512-xceH2snhtb5M9liqDsmEw56le376mTZkEX/jEb/RxNFyegNul7eNslCXP9FDj/Lcu0X8KEyMceP2ntpaHrDEVA==}

  picomatch@4.0.7:
    resolution: {integrity: sha512-qcJu88Q2IWqJsDD529JKMdwGm/dvInW4HvQnRwiH9JtihJvzGOscDtHE3x1pBKeUOTysQ8kVmLnJ2kJu7yhcGA==}
    engines: {node: '>=12'}

  postcss@8.5.35:
    resolution: {integrity: sha512-BcO2AITrmcLMT9E6ePMePF2b8zIO3bDQrwcojnCZFncJ0V5cdITS09TOST7mj1wm/lCCMPmwkYUX3kY5zdLifA==}
    engines: {node: ^10 || ^12 || >=14}

  react-dom@19.3.1:
    resolution: {integrity: sha512-Y0bARz53lhEC1NMCASs0/j+faB/zqt3R8hpvg1e8+61ZVJ4UL0UdC4cBbXfZMcIuhrfgeILTLe+ZeBCavQPtKQ==}
    peerDependencies:
      react: ^19.3.1

  react@19.3.1:
    resolution: {integrity: sha512-QNhWdt7nrgVWWQG58QuGsAR3jv3Hbe4mb4vz7w2csnHavciZJgda1CPNaldF6eVxv90ud3jUXpKlHL69gO38yw==}
    engines: {node: '>=0.10.0'}

  rolldown@1.3.4:
    resolution: {integrity: sha512-p2rq4bfBmF0M6yaR8+A89fbkBQynZI2fxUW4G07eq9kpctAkpo7q5BZ4X4Mo4XZ7HHROu33cX9PeopUFN6u+2Q==}
    engines: {node: ^20.19.0 || >=22.12.0}
    hasBin: true

  scheduler@0.28.0:
    resolution: {integrity: sha512-juorfCmIkIw8tT+p5BXSm6PJjQF/ycEYmKyzURCIt/RaZIhL+PulbQ9Yu2z1HdOJDdqDTlxA1+xKBmHXJsczAw==}

  source-map-js@1.3.0:
    resolution: {integrity: sha512-pdUVfIWcK0kCgK831ibqkZDcL7I9zljjOu0TQFnA+fiQ6y1CYqYB7RkTOHHO45FGMg5P/Mvk/+4ToQ7gAYAL5Q==}
    engines: {node: '>=6.0.0'}

  tinyglobby@0.2.17:
    resolution: {integrity: sha512-wXR/dYpcqKmfWpEdZjiKJOwCNFndD0DMnrW/cYjVGttEkBfVgcLFHoNrlj47mjOVic9yyNu65alsgF4NQyTa2g==}
    engines: {node: '>=12.0.0'}

  typescript@7.0.2:
    resolution: {integrity: sha512-8FYau96o3NKOhbjKi/qNvG/W5jhzxkbdm5sj9AbZ/5T5sWqn3hJgLfGx27sRKZWTvyzCP8dLRBTf5tBTSRVUNA==}
    engines: {node: '>=16.20.0'}
    hasBin: true

  vite@8.4.1:
    resolution: {integrity: sha512-2bl8n3+GkKBKQQR8CZC+t+3NvjWCBNh9S0Dbfu7hr7+Jjeg71jcZk7uKF6mo8GZXjIws+Nl6jhvAfHUO320VuQ==}
    engines: {node: ^20.19.0 || >=22.12.0}
    hasBin: true
    peerDependencies:
      '@types/node': ^20.19.0 || >=22.12.0
      '@vitejs/devtools': ^0.7.1 || ^0.8.0
      esbuild: ^0.27.0 || ^0.28.0
      jiti: '>=1.21.0'
      less: ^4.0.0
      sass: ^1.70.0
      sass-embedded: ^1.70.0
      stylus: '>=0.54.8'
      sugarss: ^5.0.0
      terser: ^5.16.0
      tsx: ^4.8.1
      yaml: ^2.4.2
    peerDependenciesMeta:
      '@types/node':
        optional: true
      '@vitejs/devtools':
        optional: true
      esbuild:
        optional: true
      jiti:
        optional: true
      less:
        optional: true
      sass:
        optional: true
      sass-embedded:
        optional: true
      stylus:
        optional: true
      sugarss:
        optional: true
      terser:
        optional: true
      tsx:
        optional: true
      yaml:
        optional: true

snapshots:

  '@oxc-project/types@0.160.0': {}

  '@rolldown/binding-android-arm-eabi@1.3.4':
    optional: true

  '@rolldown/binding-android-arm64@1.3.4':
    optional: true

  '@rolldown/binding-darwin-arm64@1.3.4':
    optional: true

  '@rolldown/binding-darwin-x64@1.3.4':
    optional: true

  '@rolldown/binding-freebsd-x64@1.3.4':
    optional: true

  '@rolldown/binding-linux-arm-gnueabihf@1.3.4':
    optional: true

  '@rolldown/binding-linux-arm64-gnu@1.3.4':
    optional: true

  '@rolldown/binding-linux-arm64-musl@1.3.4':
    optional: true

  '@rolldown/binding-linux-ppc64-gnu@1.3.4':
    optional: true

  '@rolldown/binding-linux-s390x-gnu@1.3.4':
    optional: true

  '@rolldown/binding-linux-x64-gnu@1.3.4':
    optional: true

  '@rolldown/binding-linux-x64-musl@1.3.4':
    optional: true

  '@rolldown/binding-openharmony-arm64@1.3.4':
    optional: true

  '@rolldown/binding-wasm32-wasi@1.3.4':
    dependencies:
      '@oxc-project/types': 0.160.0
    optional: true

  '@rolldown/binding-win32-arm64-msvc@1.3.4':
    optional: true

  '@rolldown/binding-win32-x64-msvc@1.3.4':
    optional: true

  '@rolldown/pluginutils@1.1.2': {}

  '@types/react-dom@19.3.0(@types/react@19.3.3)':
    dependencies:
      '@types/react': 19.3.3

  '@types/react@19.3.3':
    dependencies:
      csstype: 3.2.4

  '@typescript/typescript-aix-ppc64@7.0.2':
    optional: true

  '@typescript/typescript-darwin-arm64@7.0.2':
    optional: true

  '@typescript/typescript-darwin-x64@7.0.2':
    optional: true

  '@typescript/typescript-freebsd-arm64@7.0.2':
    optional: true

  '@typescript/typescript-freebsd-x64@7.0.2':
    optional: true

  '@typescript/typescript-linux-arm64@7.0.2':
    optional: true

  '@typescript/typescript-linux-arm@7.0.2':
    optional: true

  '@typescript/typescript-linux-loong64@7.0.2':
    optional: true

  '@typescript/typescript-linux-mips64el@7.0.2':
    optional: true

  '@typescript/typescript-linux-ppc64@7.0.2':
    optional: true

  '@typescript/typescript-linux-riscv64@7.0.2':
    optional: true

  '@typescript/typescript-linux-s390x@7.0.2':
    optional: true

  '@typescript/typescript-linux-x64@7.0.2':
    optional: true

  '@typescript/typescript-netbsd-arm64@7.0.2':
    optional: true

  '@typescript/typescript-netbsd-x64@7.0.2':
    optional: true

  '@typescript/typescript-openbsd-arm64@7.0.2':
    optional: true

  '@typescript/typescript-openbsd-x64@7.0.2':
    optional: true

  '@typescript/typescript-sunos-x64@7.0.2':
    optional: true

  '@typescript/typescript-win32-arm64@7.0.2':
    optional: true

  '@typescript/typescript-win32-x64@7.0.2':
    optional: true

  '@vitejs/plugin-react@6.3.1(vite@8.4.1)':
    dependencies:
      '@rolldown/pluginutils': 1.1.2
      vite: 8.4.1

  csstype@3.2.4: {}

  detect-libc@2.1.2: {}

  fdir@6.5.0(picomatch@4.0.7):
    optionalDependencies:
      picomatch: 4.0.7

  fsevents@2.3.3:
    optional: true

  lightningcss-android-arm64@1.33.0:
    optional: true

  lightningcss-darwin-arm64@1.33.0:
    optional: true

  lightningcss-darwin-x64@1.33.0:
    optional: true

  lightningcss-freebsd-x64@1.33.0:
    optional: true

  lightningcss-linux-arm-gnueabihf@1.33.0:
    optional: true

  lightningcss-linux-arm64-gnu@1.33.0:
    optional: true

  lightningcss-linux-arm64-musl@1.33.0:
    optional: true

  lightningcss-linux-x64-gnu@1.33.0:
    optional: true

  lightningcss-linux-x64-musl@1.33.0:
    optional: true

  lightningcss-win32-arm64-msvc@1.33.0:
    optional: true

  lightningcss-win32-x64-msvc@1.33.0:
    optional: true

  lightningcss@1.33.0:
    dependencies:
      detect-libc: 2.1.2
    optionalDependencies:
      lightningcss-android-arm64: 1.33.0
      lightningcss-darwin-arm64: 1.33.0
      lightningcss-darwin-x64: 1.33.0
      lightningcss-freebsd-x64: 1.33.0
      lightningcss-linux-arm-gnueabihf: 1.33.0
      lightningcss-linux-arm64-gnu: 1.33.0
      lightningcss-linux-arm64-musl: 1.33.0
      lightningcss-linux-x64-gnu: 1.33.0
      lightningcss-linux-x64-musl: 1.33.0
      lightningcss-win32-arm64-msvc: 1.33.0
      lightningcss-win32-x64-msvc: 1.33.0

  nanoid@3.3.20: {}

  napi-windows-process-start-time@0.1.0:
    optional: true

  picocolors@1.1.1: {}

  picomatch@4.0.7: {}

  postcss@8.5.35:
    dependencies:
      nanoid: 3.3.20
      picocolors: 1.1.1
      source-map-js: 1.3.0

  react-dom@19.3.1(react@19.3.1):
    dependencies:
      react: 19.3.1
      scheduler: 0.28.0

  react@19.3.1: {}

  rolldown@1.3.4:
    dependencies:
      '@oxc-project/types': 0.160.0
      '@rolldown/pluginutils': 1.1.2
    optionalDependencies:
      '@rolldown/binding-android-arm-eabi': 1.3.4
      '@rolldown/binding-android-arm64': 1.3.4
      '@rolldown/binding-darwin-arm64': 1.3.4
      '@rolldown/binding-darwin-x64': 1.3.4
      '@rolldown/binding-freebsd-x64': 1.3.4
      '@rolldown/binding-linux-arm-gnueabihf': 1.3.4
      '@rolldown/binding-linux-arm64-gnu': 1.3.4
      '@rolldown/binding-linux-arm64-musl': 1.3.4
      '@rolldown/binding-linux-ppc64-gnu': 1.3.4
      '@rolldown/binding-linux-s390x-gnu': 1.3.4
      '@rolldown/binding-linux-x64-gnu': 1.3.4
      '@rolldown/binding-linux-x64-musl': 1.3.4
      '@rolldown/binding-openharmony-arm64': 1.3.4
      '@rolldown/binding-wasm32-wasi': 1.3.4
      '@rolldown/binding-win32-arm64-msvc': 1.3.4
      '@rolldown/binding-win32-x64-msvc': 1.3.4

  scheduler@0.28.0: {}

  source-map-js@1.3.0: {}

  tinyglobby@0.2.17:
    dependencies:
      fdir: 6.5.0(picomatch@4.0.7)
      picomatch: 4.0.7

  typescript@7.0.2:
    optionalDependencies:
      '@typescript/typescript-aix-ppc64': 7.0.2
      '@typescript/typescript-darwin-arm64': 7.0.2
      '@typescript/typescript-darwin-x64': 7.0.2
      '@typescript/typescript-freebsd-arm64': 7.0.2
      '@typescript/typescript-freebsd-x64': 7.0.2
      '@typescript/typescript-linux-arm': 7.0.2
      '@typescript/typescript-linux-arm64': 7.0.2
      '@typescript/typescript-linux-loong64': 7.0.2
      '@typescript/typescript-linux-mips64el': 7.0.2
      '@typescript/typescript-linux-ppc64': 7.0.2
      '@typescript/typescript-linux-riscv64': 7.0.2
      '@typescript/typescript-linux-s390x': 7.0.2
      '@typescript/typescript-linux-x64': 7.0.2
      '@typescript/typescript-netbsd-arm64': 7.0.2
      '@typescript/typescript-netbsd-x64': 7.0.2
      '@typescript/typescript-openbsd-arm64': 7.0.2
      '@typescript/typescript-openbsd-x64': 7.0.2
      '@typescript/typescript-sunos-x64': 7.0.2
      '@typescript/typescript-win32-arm64': 7.0.2
      '@typescript/typescript-win32-x64': 7.0.2

  vite@8.4.1:
    dependencies:
      lightningcss: 1.33.0
      picomatch: 4.0.7
      postcss: 8.5.35
      rolldown: 1.3.4
      tinyglobby: 0.2.17
    optionalDependencies:
      fsevents: 2.3.3
      napi-windows-process-start-time: 0.1.0
X
mkdir -p '.'
cat > 'pnpm-workspace.yaml' <<'X'
allowBuilds:
  esbuild: true
X
mkdir -p 'src'
cat > 'src/App.tsx' <<'X'
import { useState } from 'react'
import { PlotsPage } from './pages/PlotsPage'
import { WaitingListPage } from './pages/WaitingListPage'

export function App() {
  const [page, setPage] = useState<'plots' | 'waiting'>('plots')
  return (
    <main style={{ maxWidth: 960, margin: '0 auto', padding: 16 }}>
      <nav style={{ display: 'flex', gap: 12 }}>
        <a href="#plots" onClick={() => setPage('plots')}>Free plots</a>
        <a href="#waiting" onClick={() => setPage('waiting')}>Waiting list</a>
      </nav>
      {page === 'plots' ? <PlotsPage /> : <WaitingListPage />}
    </main>
  )
}
X
mkdir -p 'src/components'
cat > 'src/components/ActionButton.css' <<'X'
.action { background: #2f6b3a; color: white; border: none; border-radius: 6px; padding: 10px 14px; }
.action-danger { background: #b5402f; }
X
mkdir -p 'src/components'
cat > 'src/components/ActionButton.tsx' <<'X'
import './ActionButton.css'

interface Props { label: string; danger?: boolean; onPress: () => void }

export function ActionButton({ label, danger = false, onPress }: Props) {
  return <button className={danger ? 'action action-danger' : 'action'} onClick={onPress}>{label}</button>
}
X
mkdir -p 'src/components'
cat > 'src/components/Button.css' <<'X'
.btn { background: var(--green); color: #ffffff; border: 0; border-radius: var(--radius); padding: 8px 16px; }
.btn:disabled { background: #9db8a2; }
X
mkdir -p 'src/components'
cat > 'src/components/Button.tsx' <<'X'
import type { ButtonHTMLAttributes } from 'react'
import './Button.css'

export function Button({ className = '', ...rest }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button className={`btn ${className}`} {...rest} />
}
X
mkdir -p 'src/components'
cat > 'src/components/Message.tsx' <<'X'
interface Props { kind: 'info' | 'error'; text: string }

export function Message({ kind, text }: Props) {
  return <div style={{ color: kind === 'error' ? '#a63d2f' : '#555', padding: 8 }}>{text}</div>
}
X
mkdir -p 'src/components'
cat > 'src/components/PlotCard.css' <<'X'
.plot-card { background: #fff; border: 1px solid #ddd5c3; border-radius: var(--radius); padding: calc(var(--gap) * 2); }
.plot-card h3 { margin: 0 0 6px; color: var(--green); }
X
mkdir -p 'src/components'
cat > 'src/components/PlotCard.tsx' <<'X'
import type { ReactNode } from 'react'
import './PlotCard.css'

interface Props { name: string; size: number; children?: ReactNode }

export function PlotCard({ name, size, children }: Props) {
  return (
    <article className="plot-card">
      <h3>{name}</h3>
      <p>{size} m²</p>
      {children}
    </article>
  )
}
X
mkdir -p 'src'
cat > 'src/main.tsx' <<'X'
import { createRoot } from 'react-dom/client'
import { App } from './App'
import './theme.css'

createRoot(document.getElementById('root')!).render(<App />)
X
mkdir -p 'src/pages'
cat > 'src/pages/PlotsPage.css' <<'X'
.plots h1 { color: #2f6b3a; font-size: 28px; }
.plots-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.plots .btn { margin-top: 12px; }
X
mkdir -p 'src/pages'
cat > 'src/pages/PlotsPage.tsx' <<'X'
import { useEffect, useState } from 'react'
import { Button } from '../components/Button'
import { Message } from '../components/Message'
import { PlotCard } from '../components/PlotCard'
import './PlotsPage.css'

interface Plot { id: string; name: string; sizeSqm: number; reservedUntil: string | null }

export function PlotsPage() {
  const [plots, setPlots] = useState<Plot[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/plots?free=true')
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then(setPlots)
      .catch(() => setError('Something went wrong'))
  }, [])

  async function reserve(id: string) {
    const r = await fetch(`/api/plots/${id}/reservation`, { method: 'POST' })
    if (!r.ok) setError('Something went wrong')
  }

  if (error) return <Message kind="error" text={error} />
  if (!plots) return <Message kind="info" text="Loading" />
  return (
    <section className="plots">
      <h1>Free plots</h1>
      <div className="plots-grid">
        {plots.map((p) => (
          <PlotCard key={p.id} name={p.name} size={p.sizeSqm}>
            <Button onClick={() => reserve(p.id)}>Reserve</Button>
          </PlotCard>
        ))}
      </div>
    </section>
  )
}
X
mkdir -p 'src/pages'
cat > 'src/pages/WaitingListPage.css' <<'X'
.waiting h1 { color: var(--green); font-size: 26px; }
.waiting td { padding: 6px 10px; border-bottom: 1px solid #ccc; }
.export { background: transparent; border: 1px solid rgb(47, 107, 58); color: #2e6a39; padding: 7px 15px; }
X
mkdir -p 'src/pages'
cat > 'src/pages/WaitingListPage.tsx' <<'X'
import { useEffect, useState } from 'react'
import { ActionButton } from '../components/ActionButton'
import './WaitingListPage.css'

interface Entry { id: string; applicant: string; since: string }

export function WaitingListPage() {
  const [entries, setEntries] = useState<Entry[]>([])
  useEffect(() => {
    fetch('/api/waiting-list').then((r) => r.json()).then(setEntries)
  }, [])
  return (
    <section className="waiting">
      <h1>Waiting list</h1>
      <table>
        <tbody>
          {entries.map((e) => (
            <tr key={e.id}>
              <td>{e.applicant}</td>
              <td>{e.since}</td>
              <td><ActionButton label="Remove" danger onPress={() => fetch(`/api/waiting-list/${e.id}`, { method: 'DELETE' })} /></td>
            </tr>
          ))}
        </tbody>
      </table>
      <button className="export" onClick={() => window.print()}>Print the list</button>
    </section>
  )
}
X
mkdir -p 'src'
cat > 'src/theme.css' <<'X'
:root {
  --green: #2f6b3a;
  --sand: #f4efe4;
  --brick: #a63d2f;
  --ink: #222222;
  --gap: 8px;
  --radius: 4px;
}
body { margin: 0; font-family: system-ui, sans-serif; color: var(--ink); background: var(--sand); }
X
mkdir -p '.'
cat > 'tsconfig.json' <<'X'
{
  "compilerOptions": {
    "target": "ES2023", "lib": ["ES2023", "DOM", "DOM.Iterable"], "module": "ESNext", "moduleResolution": "bundler",
    "jsx": "react-jsx", "strict": true, "noEmit": true, "skipLibCheck": true, "types": ["vite/client"]
  },
  "include": ["src"]
}
X
mkdir -p '.'
cat > 'vite.config.ts' <<'X'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({ plugins: [react()], server: { proxy: { '/api': 'http://localhost:8080' } } })
X
mkdir -p '.ui-skills'
cat > '.ui-skills/ui-setup.md' <<'X'
---
# What the frontend is built with, for people and agents: no script reads it.
stack: {framework: react, language: typescript, build: vite, tests: vitest}
# The contract the backend publishes, the types generated from it, and the command that writes them to {out}.
# From step 2; null when the frontend calls no API.
api_contract: null
api_types: null
api_types_command: null
# How page stories get their data: fake-client (a fake of the data layer) | msw (simulated responses, for screens
# that still call the API themselves). The ui-feature skill reads it
api_simulation: fake-client
# Folder of the project's decision records, which ui-reviewer reads; null when there is none.
decisions_dir: null
# Choices nobody has confirmed yet: {choice, taken, who}
open_choices: []
---

# ui-setup tailoring

Choices of this project for the frontend as a whole. Scripts read only its front matter.
X
mkdir -p '.ui-skills'
cat > '.ui-skills/ui-check.md' <<'X'
---
step: 1                             # the step of the setup the project is at; ui-setup raises it. Without it, 3
storybook_major: 11
source_dir: src
scan_dirs: [src, tests, .storybook]
import_aliases: {}                  # as in tsconfig paths: {'@/': 'src/'}
violations_baseline: ui/violations/baseline.json
visual_dir: ui/visual
storybook_static_dir: storybook-static
key_page_tag: key-page
visual_command: pnpm exec playwright test --project=visual --pass-with-no-tests
base_ref: main               # a ref that resolves here: the local branch when there is no remote
# Paths from the project's root. When the project is a subfolder of the repository, a leading / starts from the
# repository's root: /.github/**
protected_in_feature_changes:
  - ui/visual/**
  - ui/violations/**
  - .ui-skills/**
  - .oxlintrc.json
  - .storybook/**
  - vite.config.ts
  - playwright.config.ts
  - terrazzo.config.ts
  - tsconfig*.json
  - package.json
  - pnpm-lock.yaml
  - pnpm-workspace.yaml
  - tests/visual/**
  - tools/**
  - .github/**
ci_only_levels: [slow]
level_budget_seconds: {fast: 120}
# How deep each level goes (principle 18). On the integration branch, and on a change going into a promotion
# branch, every level runs in full. Elsewhere the levels in changed_levels run only the parts the change reaches.
integration_branch: main
promotion_branches: []
changed_levels: [slow]
# Paths no part needs. Any other path that no part lists in `when` makes the whole level run.
unchecked_paths: ['**/*.md', docs/**, .agents/**, .claude/**, .gitignore, skills-lock.json]
# A part is installed from its `step` on. It runs when the change touches a path in its `when`, or always without `when`; it also runs the parts in
# its `needs`. In a `when`, {kit_dir} stands for the setting of that name, in any tailoring file. With --changed, `changed` replaces `run`: {files} becomes the changed files that match `files`
# (`run` is used when a changed file does not match), {base} the base of the change.
levels:
  fast:
    - {part: tailoring, step: 1, run: node .ui-skills/scripts/ui-check.mjs tailoring}
    - {part: toolchain, step: 2, run: node .ui-skills/scripts/ui-check.mjs toolchain}
    - part: tokens
      step: 1
      run: node .ui-skills/scripts/check-tokens.mjs
      when: [tokens/**, '{tokens_out}/**', terrazzo.config.ts, package.json, pnpm-lock.yaml]
    - part: lint
      step: 1
      run: pnpm exec oxlint --deny-warnings
      changed: pnpm exec oxlint --deny-warnings {files}
      files: ['**/*.ts', '**/*.tsx', '**/*.js', '**/*.jsx', '**/*.mjs']
      when: ['**/*.ts', '**/*.tsx', '**/*.js', '**/*.jsx', '**/*.mjs', .oxlintrc.json, package.json, pnpm-lock.yaml]
    - part: ui-lint
      step: 1
      run: node .ui-skills/scripts/ui-check.mjs ui-lint
      changed: node .ui-skills/scripts/ui-check.mjs ui-lint {files}
      files: ['**/*.css', '**/*.ts', '**/*.tsx', '**/*.js', '**/*.jsx', '**/*.mjs', '**/*.cjs']
      when: ['{source_dir}/**', tests/**, .storybook/**, ui/violations/**]
    - part: types
      step: 1
      run: pnpm exec tsc -b
      when: ['**/*.ts', '**/*.tsx', 'tsconfig*.json', package.json, pnpm-lock.yaml]
    - part: coverage
      step: 1
      run: node .ui-skills/scripts/ui-check.mjs coverage
      when: ['{kit_dir}/**', '{features_dir}/**', '{contracts_dir}/**', '{proposals_dir}/**', '{matrices_dir}/**', ui/violations/**]
    - part: api-types
      step: 2
      run: node .ui-skills/scripts/ui-check.mjs api-types
      when: [api/**, '{data_dir}/**', tools/api-types/**, package.json, pnpm-lock.yaml]
    - {part: diff, step: 1, run: node .ui-skills/scripts/ui-check.mjs diff}
    - part: stories
      step: 2
      run: pnpm exec vitest run --project=storybook
      changed: pnpm exec vitest run --project=storybook --changed {base} --passWithNoTests
      when: ['{source_dir}/**', .storybook/**, tokens/**, '*.ts', package.json, pnpm-lock.yaml]
  slow:
    - part: build
      step: 3
      run: pnpm run build && pnpm run build-storybook --quiet
      when: ['{source_dir}/**', .storybook/**, tokens/**, index.html, public/**, '*.ts', 'tsconfig*.json', package.json, pnpm-lock.yaml]
    - part: visual
      step: 3
      run: node .ui-skills/scripts/ui-check.mjs visual
      when: ['{source_dir}/**', .storybook/**, tokens/**, ui/visual/**, tests/visual/**, playwright.config.ts, package.json, pnpm-lock.yaml]
      needs: [build]
    - part: e2e
      step: 3
      run: pnpm exec playwright test --project=e2e
      when: ['{source_dir}/**', tests/e2e/**, index.html, public/**, '*.ts', package.json, pnpm-lock.yaml]
      needs: [build]
---

# ui-check tailoring

Checks of this project, in two levels. Scripts read only its front matter.

## Notes

- Steps: 1, tokens and lint; 2, Storybook with the state matrices and the API types; 3, visual references and the
  slow level.
- The slow level runs only in CI: visual references are rendered there, in a pinned browser image.
- On a pull request into `main` the slow level runs only the parts the change reaches; on `main` it runs in full.
  A defect that a full run finds after a reduced one passed is a scope miss: add its path to the `when` of the
  part that found it.
X
mkdir -p '.ui-skills'
cat > '.ui-skills/ui-tokens.md' <<'X'
---
tokens_tool: terrazzo
tokens_resolver: tokens/tokens.resolver.json
tokens_out: src/tokens
primitive_token_prefixes: [color-palette-, space-scale-]
---

# ui-tokens tailoring

Choices of this project for the design tokens. Scripts read only its front matter.
X
mkdir -p '.ui-skills'
cat > '.ui-skills/ui-kit.md' <<'X'
---
kit_type: own-kit                   # own-kit | adopted-library
kit_packages: []                    # packages only the kit imports: the adopted library, or the primitives under an own kit
kit_elements: []                    # native elements the kit has a component for, such as [button, input]
kit_dir: src/components
kit_class_prefix: kit-              # one prefix, or a list for a kit older than the setup: new components take the last
contracts_dir: ui/contracts
proposals_dir: ui/proposals
patterns_dir: ui/patterns
kit_approver: interface-owner
---

# ui-kit tailoring

Choices of this project for the UI kit. Scripts read only its front matter.
X
mkdir -p '.ui-skills'
cat > '.ui-skills/ui-feature.md' <<'X'
---
features_dir: src/pages
matrices_dir: ui/features
data_dir: src/data
container_suffix: .container.tsx
prototype_dir: src/prototype
feature_approver: frontend-owner
---

# ui-feature tailoring

Choices of this project for features. Scripts read only its front matter.
X
mkdir -p 'ui/violations'
cat > 'ui/violations/baseline.json' <<'X'
{
  "version": 1,
  "counts": {}
}
X
mkdir -p '.ui-skills/scripts'
cat > '.ui-skills/scripts/ui-check.mjs' <<'X'
#!/usr/bin/env node
// Checks of the frontend flow, run from the project root. Exit status: 0 passed, 1 failed, 3 not run, 2 usage.
import { spawnSync } from 'node:child_process'
import { appendFileSync, existsSync, rmSync } from 'node:fs'
import path from 'node:path'
import { apiTypesFindings } from './lib/api-types.mjs'
import { checkFeatures, checkKit, checkProposals, FREEZABLE } from './lib/coverage.mjs'
import { guardChange, toProjectPaths } from './lib/diff-guard.mjs'
import { changedFiles, projectPrefix } from './lib/git.mjs'
import { lintContext, lintProject, LINT_RULES } from './lib/lint.mjs'
import { combine, EXIT, FAIL, NOT_RUN, NotRunError, outcomeOfExit, PASS, USAGE_ERROR } from './lib/outcome.mjs'
import { loadSettings, setting } from './lib/project.mjs'
import { applyBaseline, countViolations, readBaseline, writeBaseline } from './lib/ratchet.mjs'
import { printCheck } from './lib/report.mjs'
import { convertTailoring, inspectTailoring } from './lib/tailoring.mjs'
import { checkToolchain } from './lib/toolchain.mjs'
import { branchContext, CHANGED, expandWhen, levelDepth, partCommand, partsAtStep, projectStep, selectParts, STEPS } from './lib/selection.mjs'
import { startRun } from './lib/trace.mjs'
import { compareReferences, existingReferences, visualContext, visualStories } from './lib/visual.mjs'

const USAGE = `usage: ui-check.mjs <command> [options]
  ui-lint [--update-baseline] [files...]
                               style and boundary rules, inline disables, against the frozen baseline;
                               with files, only those files; the baseline also freezes the
                               components and screens nothing is written about
  api-types                    types of the API equal to those its contract generates
  coverage                     step 1: new kit components have an approved proposal; from step 2: contracts
                               and state matrices covered by stories with assertions
  diff [--base <ref>]          path of the feature and files a feature change may not touch
  toolchain                    supported Storybook version and its official skills
  tailoring [--convert]        form of the tailoring files; --convert rewrites an earlier form
  visual [--update]            visual regression of kit stories and key pages (CI only)
  level <name> [--changed|--full] [--base <ref>]
                               runs the parts of a level and gives one outcome; --changed runs only what
                               the change reaches, --full every part; by default the branch decides`

const root = process.cwd()
const trace = startRun({ skill: 'ui-check', script: 'skills/ui-check/scripts/ui-check.mjs' })
const traceFields = {}
const outcomeOf = (findings) => (findings.length > 0 ? FAIL : PASS)

function optionValue(args, name) {
  const i = args.indexOf(name)
  return i >= 0 ? args[i + 1] : undefined
}

function baseOf(settings, args) {
  return optionValue(args, '--base') ?? process.env.UI_CHECK_BASE ?? setting(settings, 'base_ref')
}

function uiLint(settings, args) {
  const only = args.filter((a) => !a.startsWith('--'))
  const scope = only.length ? new Set(only) : null
  if (scope && args.includes('--update-baseline')) {
    console.error('The baseline is rewritten only from a scan of the whole project: run --update-baseline without files.')
    return USAGE_ERROR
  }
  const violations = lintProject(root, lintContext(settings), scope)
  const baselineRel = setting(settings, 'violations_baseline')
  if (args.includes('--update-baseline')) {
    violations.push(...coverageFindings(settings).filter((f) => f.absent))
    writeBaseline(root, baselineRel, countViolations(violations))
    return printCheck('ui-lint', {
      outcome: PASS,
      notes: [`baseline ${baselineRel} rewritten with ${violations.length} violations: commit it in a change of its own`],
    })
  }
  const { grown, shrunk } = applyBaseline(violations, readBaseline(root, baselineRel), scope, LINT_RULES)
  const notes = [`${violations.length} violations, ${violations.length - grown.length} frozen in ${baselineRel}`]
  if (scope) notes.unshift(`files given: ${scope.size}; the others are not scanned`)
  if (shrunk.length) notes.push(`fewer violations than frozen, the baseline can be lowered: ${shrunk.join('; ')}`)
  return printCheck('ui-lint', { outcome: outcomeOf(grown), findings: grown, notes })
}

/** Step 1 asks new kit components for a proposal; from step 2 contracts, matrices and stories count. */
function coverageFindings(settings) {
  return projectStep(settings) < 2 ? checkProposals(root, settings) : [...checkKit(root, settings), ...checkFeatures(root, settings)]
}

function coverage(settings) {
  const all = coverageFindings(settings)
  const baselineRel = settings.violations_baseline
  const baseline = baselineRel && existsSync(path.join(root, baselineRel)) ? readBaseline(root, baselineRel) : {}
  const missing = all.filter((f) => f.absent)
  const { grown, shrunk } = applyBaseline(missing, baseline, null, FREEZABLE)
  const findings = [...all.filter((f) => !f.absent), ...grown]
  const notes = []
  if (missing.length > grown.length) notes.push(`${missing.length - grown.length} components or screens older than the setup, with nothing written about them, frozen in ${baselineRel}`)
  if (shrunk.length) notes.push(`fewer than frozen, the baseline can be lowered: ${shrunk.join('; ')}`)
  return printCheck('coverage', { outcome: outcomeOf(findings), findings, notes })
}

function apiTypes(settings) {
  const { findings, notes } = apiTypesFindings(root, settings)
  return printCheck('api-types', { outcome: outcomeOf(findings), findings, notes })
}

function diff(settings, args) {
  const base = baseOf(settings, args)
  const files = toProjectPaths(changedFiles(root, base), projectPrefix(root))
  const { features, path: actual, findings } = guardChange(root, settings, files)
  const notes = [`${files.length} files changed against ${base}`]
  notes.push(features.length ? `features: ${features.join(', ')}; path from the diff: ${actual}` : 'no feature changed')
  return printCheck('diff', { outcome: outcomeOf(findings), findings, notes })
}

function toolchain(settings) {
  const { findings, notes } = checkToolchain(root, settings)
  return printCheck('toolchain', { outcome: outcomeOf(findings), findings, notes })
}

function tailoring(args) {
  if (args.includes('--convert')) {
    const converted = convertTailoring(root)
    const notes = converted.length ? converted.map((rel) => `${rel} converted: its settings are now its front matter`) : ['no file in an earlier form']
    return printCheck('tailoring', { outcome: PASS, notes })
  }
  const findings = inspectTailoring(root)
  return printCheck('tailoring', { outcome: outcomeOf(findings), findings })
}

function runCommand(command, env = {}) {
  const result = spawnSync(command, { cwd: root, shell: true, stdio: 'inherit', env: { ...process.env, ...env } })
  if (result.error) throw new NotRunError(`cannot start "${command}": ${result.error.message}`)
  return result.status ?? 1
}

function visual(settings, args) {
  const ctx = visualContext(settings)
  const command = setting(settings, 'visual_command')
  const stories = visualStories(root, ctx)
  if (args.includes('--update')) {
    if (process.env.CI !== 'true' || process.env.UI_VISUAL_REFERENCES !== 'write') {
      console.error('Visual references are written only by the CI references workflow, never in a feature branch.')
      return USAGE_ERROR
    }
    const { orphans } = compareReferences(stories, existingReferences(root, ctx))
    for (const orphan of orphans) rmSync(path.join(root, ctx.visualDir, orphan))
    const status = runCommand(`${command} --update-snapshots=changed`)
    return printCheck('visual', { outcome: outcomeOfExit(status), notes: [`${stories.length} stories rendered: missing and changed references written, ${orphans.length} removed`] })
  }
  if (process.env.CI !== 'true') {
    return printCheck('visual', { outcome: NOT_RUN, reason: 'runs only in CI, where the references are rendered' })
  }
  const { missing, orphans } = compareReferences(stories, existingReferences(root, ctx))
  const status = runCommand(command)
  const notes = [`${stories.length - missing.length} of ${stories.length} stories compared`]
  if (orphans.length) notes.push(`references without a story, ignored: ${orphans.join(', ')}`)
  if (missing.length) notes.push(`stories without a reference: ${missing.map((s) => s.id).join(', ')}`)
  let outcome = outcomeOfExit(status)
  if (outcome === PASS && missing.length) outcome = NOT_RUN
  const reason = outcome === NOT_RUN ? 'new stories need references from the references workflow' : ''
  return printCheck('visual', { outcome, notes, reason })
}

const SKIPPED = 'skipped'
const LATER = 'later'

function writeSummary(name, rows, overall, notes) {
  const label = { [PASS]: 'passed', [FAIL]: 'failed', [NOT_RUN]: 'not run', [SKIPPED]: 'skipped' }
  const lines = [`## Level ${name}: ${label[overall]}`, '', ...notes.map((n) => `- ${n}`), ...(notes.length ? [''] : [])]
  lines.push('| Part | Outcome | Seconds |', '|---|---|---|')
  for (const r of rows) lines.push(`| ${r.part} | ${r.outcome === LATER ? `not installed (step ${r.step})` : label[r.outcome]} | ${r.seconds} |`)
  const text = lines.join('\n')
  process.stdout.write(`\n${text}\n`)
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${text}\n`)
}

/** Files the change touches, as project paths; null when the diff cannot be computed. */
function changeOf(base) {
  try {
    return toProjectPaths(changedFiles(root, base), projectPrefix(root))
  } catch (error) {
    if (error instanceof NotRunError) return null
    throw error
  }
}

/** Parts to run and their commands; parts left out are skipped, with the reason in the notes. */
function planLevel(settings, name, parts, args) {
  const force = args.includes('--changed') ? CHANGED : args.includes('--full') ? 'full' : null
  const { depth, reason } = levelDepth(settings, name, { ...branchContext(root), force })
  const notes = [`depth: ${depth} (${reason})`]
  if (depth !== CHANGED) return { notes, commands: new Map(parts.map((p) => [p.part, p.run])) }
  const base = baseOf(settings, args)
  const otherWhen = expandWhen(Object.values(settings.levels).flat(), settings).map((p) => p?.when ?? [])
  const { full, selected } = selectParts(parts, changeOf(base), { unchecked: settings.unchecked_paths ?? [], otherWhen })
  if (full) notes.push(full)
  const exists = (rel) => existsSync(path.join(root, rel))
  const commands = new Map([...selected].map(([part, files]) => {
    const p = parts.find((x) => x.part === part)
    return [part, partCommand(p, files, base, exists)]
  }))
  if (commands.size < parts.length) {
    const where = (settings.changed_levels ?? []).includes(name) && settings.integration_branch
      ? `on ${settings.integration_branch}`
      : 'in CI, where this level runs in full'
    notes.push(`skipped parts are not reached by the change against ${base}; they run ${where}`)
  }
  return { notes, commands }
}

function level(settings, args) {
  const name = args[0]
  const declared = setting(settings, 'levels')[name]
  if (!Array.isArray(declared) || declared.length === 0) throw new NotRunError(`level "${name}" has no parts in the tailoring`)
  const step = projectStep(settings)
  const { installed: parts, later } = partsAtStep(expandWhen(declared, settings), step)
  const laterRows = later.map((p) => ({ part: p.part, step: p.step, outcome: LATER, ms: 0, seconds: '0.0' }))
  const stepNote = `step ${step} of 3: ${STEPS[step]}`
  if (parts.length === 0) {
    writeSummary(name, laterRows, NOT_RUN, [stepNote, `the ${name} level starts at step ${Math.min(...later.map((p) => p.step))}`])
    return EXIT[NOT_RUN]
  }
  const ciOnly = (settings.ci_only_levels ?? []).includes(name)
  const { notes, commands } = ciOnly && process.env.CI !== 'true'
    ? { notes: ['runs only in CI'], commands: new Map(parts.map((p) => [p.part, null])) }
    : planLevel(settings, name, parts, args.slice(1))
  const rows = []
  for (const { part } of parts) {
    const started = Date.now()
    let outcome = SKIPPED
    if (commands.has(part)) outcome = commands.get(part) === null ? NOT_RUN : outcomeOfExit(runCommand(commands.get(part)))
    const ms = Date.now() - started
    rows.push({ part, outcome, ms, seconds: (ms / 1000).toFixed(1) })
  }
  const ran = rows.filter((r) => r.outcome !== SKIPPED)
  const overall = combine(ran.map((r) => r.outcome))
  traceFields.phases = rows.map((r) => ({ name: r.part, duration_ms: r.ms, ...(r.outcome === SKIPPED ? {} : { outcome: traceOutcomeOf[r.outcome] }) }))
  writeSummary(name, [...rows, ...laterRows], overall, [stepNote, ...notes])
  const budget = settings.level_budget_seconds?.[name]
  const total = rows.reduce((sum, r) => sum + Number(r.seconds), 0)
  if (budget && total > budget) console.warn(`Level ${name} took ${total.toFixed(0)} s, over its budget of ${budget} s.`)
  return EXIT[overall]
}

const traceOutcomeOf = { [PASS]: 'ok', [FAIL]: 'failed', [NOT_RUN]: 'not_run' }
const COMMANDS = { 'ui-lint': uiLint, 'api-types': apiTypes, coverage, diff, toolchain, visual, level }
const WITHOUT_SETTINGS = { tailoring }

function main(argv) {
  const [command, ...args] = argv
  const run = COMMANDS[command]
  const runAlone = WITHOUT_SETTINGS[command]
  if (!run && !runAlone) {
    console.error(USAGE)
    return USAGE_ERROR
  }
  traceFields.command = command
  try {
    return runAlone ? runAlone(args) : run(loadSettings(root), args)
  } catch (error) {
    if (!(error instanceof NotRunError)) console.error(error.stack)
    return printCheck(command, { outcome: NOT_RUN, reason: error.message })
  }
}

const status = main(process.argv.slice(2))
process.exitCode = status
trace.end(status, traceFields)
X
mkdir -p '.ui-skills/scripts/lib'
cat > '.ui-skills/scripts/lib/trace.mjs' <<'X'
// Execution traces: one JSON line per run, appended to <plugin>.jsonl in the folder named by HARNESS_TRACE_DIR.
// Without the variable nothing is written. A trace that cannot be written is dropped: the run is unchanged.
import { appendFileSync, mkdirSync } from 'node:fs'
import path from 'node:path'

/** The plugin as its manifest names it. The scripts run from a copy in the project, away from the manifest. */
export const PLUGIN = { name: 'ui-skills', version: '0.2.1' }

const VARIABLE = 'HARNESS_TRACE_DIR'

/** Trace outcome of an exit status: 0 ok, 1 failed, anything else (3 not run, 2 usage) not run. */
export function traceOutcome(status) {
  if (status === 0) return 'ok'
  if (status === 1) return 'failed'
  return 'not_run'
}

/** The folder for the traces; null when the variable is unset or not an absolute path. */
export function traceFolder(env = process.env) {
  const dir = env[VARIABLE]
  return dir && path.isAbsolute(dir) ? dir : null
}

/** Appends one event; returns whether it was written. Never throws. */
export function writeTrace(event, env = process.env) {
  const dir = traceFolder(env)
  if (!dir) return false
  try {
    mkdirSync(dir, { recursive: true })
    appendFileSync(path.join(dir, `${PLUGIN.name}.jsonl`), `${JSON.stringify(event)}\n`)
    return true
  } catch {
    return false
  }
}

/** Starts timing a run of a script; `end` writes its event with the exit status and optional extra fields. */
export function startRun({ skill, script }) {
  const started = new Date()
  const clock = performance.now()
  return {
    end(status, extra = {}) {
      writeTrace({
        plugin: PLUGIN.name,
        version: PLUGIN.version,
        skill,
        script,
        start: started.toISOString(),
        duration_ms: Math.round(performance.now() - clock),
        outcome: traceOutcome(status),
        ...extra,
      })
    },
  }
}
X
ln -s 'AGENTS.md' 'CLAUDE.md'
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
