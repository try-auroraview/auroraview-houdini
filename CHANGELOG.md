# Changelog

## [0.1.2](https://github.com/try-auroraview/auroraview-houdini/compare/auroraview-houdini-v0.1.1...auroraview-houdini-v0.1.2) (2026-12-22)


### Bug Fixes

* upload assets during release replay ([0f25e14](https://github.com/try-auroraview/auroraview-houdini/commit/0f25e14add3fe1efe91ef0a63fdd7ed48f6b090c))
* upload assets during release replay ([8911417](https://github.com/try-auroraview/auroraview-houdini/commit/89114170786fe03db2cf5e051a3e48eeb1c2a7ce))
* validate adapter artifacts on release runner ([8da50d0](https://github.com/try-auroraview/auroraview-houdini/commit/8da50d03656714b0bc64efb38d760c3cc2258fa9))
* validate adapter artifacts on release runner ([22e3752](https://github.com/try-auroraview/auroraview-houdini/commit/22e375246f523a9bfef1e05d9606b0101adca9c9))

## [0.1.1](https://github.com/try-auroraview/auroraview-houdini/compare/auroraview-houdini-v0.1.0...auroraview-houdini-v0.1.1) (2026-12-22)


### Features

* **contract:** add host-adapter and render-backend contracts ([62821c0](https://github.com/try-auroraview/auroraview-houdini/commit/62821c0537ac478a44c029a711130e622a1f7c31))
* expose the Houdini main window through the UI dispatcher ([6e9c78f](https://github.com/try-auroraview/auroraview-houdini/commit/6e9c78fae428f8443ff1ba58245a9fdbb8af81b4))
* extract standalone Houdini host adapter ([290f980](https://github.com/try-auroraview/auroraview-houdini/commit/290f980c6d1a5d6d6448fde180284705b0f5370a))
* initial project setup with comprehensive tests and CI/CD ([31bbc7c](https://github.com/try-auroraview/auroraview-houdini/commit/31bbc7cd6bef87a8c40696cd714cc1817970c0d3))
* mount existing frontends in Houdini Python Panels ([fead3fa](https://github.com/try-auroraview/auroraview-houdini/commit/fead3fa95f1027c80efb88cf82991b2f16ea1806))
* **thread-safety:** add DCC thread-safe utilities and WebView dcc_mode support ([1ef1bad](https://github.com/try-auroraview/auroraview-houdini/commit/1ef1bad06dce4d5a5aea2a20ee5d1a76615897f9))
* **thread-safety:** add deadlock prevention and timeout protection ([b09d279](https://github.com/try-auroraview/auroraview-houdini/commit/b09d279c04573f6e5e562a161b5e56edce26e63b))
* **utils:** add thread dispatcher for DCC main thread execution ([648b7ac](https://github.com/try-auroraview/auroraview-houdini/commit/648b7ac0a6b9398b8c35171029db47424c149d32))


### Bug Fixes

* dispatch Houdini worker calls without blocking the UI owner ([6335841](https://github.com/try-auroraview/auroraview-houdini/commit/6335841f42e8e28baf43e1a5aebf0768c4b53680))
* register Houdini without probing unrelated hosts ([bd7c47b](https://github.com/try-auroraview/auroraview-houdini/commit/bd7c47b07bc4efbbc7d23acbcd08ca18a4b1ae0f))
* register Houdini without probing unrelated hosts ([94d2224](https://github.com/try-auroraview/auroraview-houdini/commit/94d22241e29102122709e8cc8bf8cab4023a44c2))
* support replaying component releases ([ad6e929](https://github.com/try-auroraview/auroraview-houdini/commit/ad6e9291acc8519f61036b8737f034e62b762be4))
* trigger releases for component tags ([5c60493](https://github.com/try-auroraview/auroraview-houdini/commit/5c6049300759db2b9a7fe46dfaa8985fb2cbcc84))


### Code Refactoring

* restructure architecture and consolidate platform-specific implementations ([4276054](https://github.com/try-auroraview/auroraview-houdini/commit/427605442eff6da5bbf2f9d8a052d60a936c5774))
* use Core package registration for Houdini ([80cdec7](https://github.com/try-auroraview/auroraview-houdini/commit/80cdec75cd731599627c7dd980f90b09f3c81535))
* use Core package registration for Houdini ([1106b3b](https://github.com/try-auroraview/auroraview-houdini/commit/1106b3bef24b55ed1e2e7e47e26885c29f9e0f37))


### Documentation

* add Chinese DCC documentation ([e5cb13d](https://github.com/try-auroraview/auroraview-houdini/commit/e5cb13d8be12724fa70ca1d2b2376b5425b0a461))
* **dcc:** add thread safety sections and Substance Painter integration ([14c23ca](https://github.com/try-auroraview/auroraview-houdini/commit/14c23ca2327ff848614f8f2415bca793c8bd170d))
* migrate to VitePress documentation site and add pack examples ([e16eb4e](https://github.com/try-auroraview/auroraview-houdini/commit/e16eb4ea86057c1aaf78df927dbc0744e591387e))
* sync versions and conflict exception with Core API ([b832610](https://github.com/try-auroraview/auroraview-houdini/commit/b832610d5114eb3577239007bbd05e0b10e3aa39))
