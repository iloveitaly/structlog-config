# Changelog

## [0.16.0](https://github.com/iloveitaly/structlog-config/compare/v0.15.0...v0.16.0) (2026-12-11)


### Features

* **pytest:** expose captured_logs fixture and stash artifact directory ([ac3282d](https://github.com/iloveitaly/structlog-config/commit/ac3282df31ae0138dec882c5083d1f16fd8cf7cb))
* **tee:** add context-scoped log teeing and capture ([#168](https://github.com/iloveitaly/structlog-config/issues/168)) ([66115f5](https://github.com/iloveitaly/structlog-config/commit/66115f5c6b1e01801b2ad1bd9a0556258ca04954))


### Bug Fixes

* redirect dbos logger to structlog ([5de95e3](https://github.com/iloveitaly/structlog-config/commit/5de95e3278d9e9ef35ce424ff0c44edeb12c8fb9))


### Documentation

* add Sphinx documentation infrastructure ([#170](https://github.com/iloveitaly/structlog-config/issues/170)) ([8e7e9ab](https://github.com/iloveitaly/structlog-config/commit/8e7e9ab15ae678d4fb60981377818d538f5cdfff))
* clarify multiline docstring formatting rules ([240b208](https://github.com/iloveitaly/structlog-config/commit/240b2089783aa042f79728162907ef62eb21e454))
* document how exception objects are rendered ([#172](https://github.com/iloveitaly/structlog-config/issues/172)) ([d216374](https://github.com/iloveitaly/structlog-config/commit/d216374caf5cb5e39911768de2ebec2a26451627))
* exclude internal modules from api documentation ([7a292e7](https://github.com/iloveitaly/structlog-config/commit/7a292e7f0e43052924c399e38664bebc369a1f13))
* simplify docstring spacing guideline in instructions ([3e2bd59](https://github.com/iloveitaly/structlog-config/commit/3e2bd59d9043f3bea2df04a4184f21f8242e2019))
* update coding guidelines and commenting rules ([acbc738](https://github.com/iloveitaly/structlog-config/commit/acbc73814eebb91015fd923b78e871ab4e225b97))

## [0.15.0](https://github.com/iloveitaly/structlog-config/compare/v0.14.0...v0.15.0) (2026-08-25)


### Features

* py.typed for mypy ([#158](https://github.com/iloveitaly/structlog-config/issues/158)) ([9f8dd04](https://github.com/iloveitaly/structlog-config/commit/9f8dd049769ae444b8cf46b909ee7d5982d600c5))

## [0.14.0](https://github.com/iloveitaly/structlog-config/compare/v0.13.0...v0.14.0) (2026-05-07)


### Features

* log path info on 500 exceptions ([#125](https://github.com/iloveitaly/structlog-config/issues/125)) ([5e05d1d](https://github.com/iloveitaly/structlog-config/commit/5e05d1d48460eb2491b185e7dc9fa11167b4c4a0))

## [0.13.0](https://github.com/iloveitaly/structlog-config/compare/v0.12.4...v0.13.0) (2026-04-27)


### Features

* add flag to persist test output for all tests ([fa16b22](https://github.com/iloveitaly/structlog-config/commit/fa16b22f287fd33465871427791a61433ad6f1a1))
* **pytest:** add configuration for persisting test artifacts ([20f9dcc](https://github.com/iloveitaly/structlog-config/commit/20f9dcc49548b16fbb00f8f4f39cc6b03b73b0ac))
* **pytest:** show test nodeid in terminal summary logs ([3dd923d](https://github.com/iloveitaly/structlog-config/commit/3dd923dbdb3c44937d1b962d84d90b3e2aac56a9))


### Documentation

* update logging configuration documentation ([e5df028](https://github.com/iloveitaly/structlog-config/commit/e5df028428026d8169e22d35fb95dd36f0f23614))

## [0.12.4](https://github.com/iloveitaly/structlog-config/compare/v0.12.3...v0.12.4) (2026-03-29)


### Bug Fixes

* ensure BytesLoggerFactory uses JSON processors ([0d92f14](https://github.com/iloveitaly/structlog-config/commit/0d92f14d0a22a2406a9af220886452908aa59044))


### Documentation

* document output redirection and update install command ([9937e30](https://github.com/iloveitaly/structlog-config/commit/9937e30ff5ffee17a577bd23fc2d5ef0869aaf5a))

## [0.12.3](https://github.com/iloveitaly/structlog-config/compare/v0.12.2...v0.12.3) (2026-03-28)


### Bug Fixes

* resolve streams lazily to survive pytest capture phase resets ([f36562b](https://github.com/iloveitaly/structlog-config/commit/f36562b9562cba0ddd92f5b7ef16995d4772b40f))

## [0.12.2](https://github.com/iloveitaly/structlog-config/compare/v0.12.1...v0.12.2) (2026-03-23)


### Bug Fixes

* artifact directory paths work with the latest pytest plugin utils ([27ab414](https://github.com/iloveitaly/structlog-config/commit/27ab4146665a9835a4e4b090385c6b1c1e480b8b))

## [0.12.1](https://github.com/iloveitaly/structlog-config/compare/v0.12.0...v0.12.1) (2026-03-18)


### Bug Fixes

* handle exc_info for JSON logging and pytest output gracefully ([a9f1f61](https://github.com/iloveitaly/structlog-config/commit/a9f1f61163224afe9e78894464056086bf28df44))
* remove `fastapi-ipware` as a baseline dependency ([#104](https://github.com/iloveitaly/structlog-config/issues/104)) ([aa4de89](https://github.com/iloveitaly/structlog-config/commit/aa4de89a9533ffbac5135072f5a1eb80a9ce80a3))


### Documentation

* clarify exception handling in log processor comments ([0807c5c](https://github.com/iloveitaly/structlog-config/commit/0807c5c461fc656bed047abb8c35f9e27e192c18))
* **readme:** specify minimum version for beautiful-traceback ([b5734ef](https://github.com/iloveitaly/structlog-config/commit/b5734ef56549009b7fe1eee1ebf29ee28f105154))

## [0.12.0](https://github.com/iloveitaly/structlog-config/compare/v0.11.0...v0.12.0) (2026-03-05)


### Features

* **pytest_plugin:** add output capture and subprocess logging ([429f286](https://github.com/iloveitaly/structlog-config/commit/429f2867f02a7ffbb11e79224c1f212e065ab8e1))
* **pytest_plugin:** add slow test reporting with duration ([2e108db](https://github.com/iloveitaly/structlog-config/commit/2e108dbb2de6e9773a3faa7e118d3af497cc8564))
* **pytest_plugin:** support structured exception output with beautiful_traceback ([b360cc1](https://github.com/iloveitaly/structlog-config/commit/b360cc152830172e06b7a22d0751c03da411187d))
* **pytest:** add results.json output with failure details ([e2ae752](https://github.com/iloveitaly/structlog-config/commit/e2ae75233ebfd70c048d85528c22c82294cef061))


### Bug Fixes

* **pytest_plugin:** improve failed test reporting in summary ([9deefbf](https://github.com/iloveitaly/structlog-config/commit/9deefbfabde71bab8892fca3f60f08a511656d75))


### Documentation

* clarify subprocess capture usage in testing section ([22109b2](https://github.com/iloveitaly/structlog-config/commit/22109b2dc892b3de28033693b12dcb479e90076c))
* **pytest_plugin:** clarify exc_to_json output structure ([b957dcf](https://github.com/iloveitaly/structlog-config/commit/b957dcfc27e134b464d1c15647633a39c4b17df9))
* simplify subprocess capture docs and remove fd capture fixture tests ([7403893](https://github.com/iloveitaly/structlog-config/commit/740389390926a0ed8ad8f71685e4fd4e08486d2b))

## [0.11.0](https://github.com/iloveitaly/structlog-config/compare/v0.10.0...v0.11.0) (2026-02-17)


### Features

* **hook:** log uncaught thread exceptions with structlog ([0058136](https://github.com/iloveitaly/structlog-config/commit/0058136d5695e99055ba404c00ebbddc92d40fe6))
* **hook:** log when replacing custom excepthooks in install ([dc6670a](https://github.com/iloveitaly/structlog-config/commit/dc6670aed512e3cdea449a67eec5ad0d410b1287))
* **pytest_plugin:** persist passing test output based on PERSIST_FAILED_ONLY ([3227db3](https://github.com/iloveitaly/structlog-config/commit/3227db3b0d3a79f420a9722551ca31a81118a88e))
* **pytest_plugin:** show summary of captured structlog outputs ([2f10ce1](https://github.com/iloveitaly/structlog-config/commit/2f10ce17fc8203ee158920265fdd88605b4ddfb1))
* **pytest:** add --no-structlog flag to disable capture ([a069d43](https://github.com/iloveitaly/structlog-config/commit/a069d4377c198791ac96a58d43f4ff94ad30fe97))
* **pytest:** log output capture start with test id and mode ([f08dd1f](https://github.com/iloveitaly/structlog-config/commit/f08dd1f38d6d784293e04e3862e68116e76f16d2))


### Bug Fixes

* **pytest_plugin:** disable plugin in pdb and trace mode ([59658a5](https://github.com/iloveitaly/structlog-config/commit/59658a572f60b8199a4ad9f4e5d3bc4eab0aa46a))
* **pytest_plugin:** remove empty artifact dirs after test run ([0f9d629](https://github.com/iloveitaly/structlog-config/commit/0f9d6298b8457e05028a20e5f755e0f1405ed93e))
* **pytest_plugin:** skip fd capture when output capture disabled ([6d56fdb](https://github.com/iloveitaly/structlog-config/commit/6d56fdb7bf609eeb8ad7d48ce40de80d1a3b7dd7))
* **pytest_plugin:** skip tests do not create output files ([07ae9ff](https://github.com/iloveitaly/structlog-config/commit/07ae9ffef6a8cee6e6c1f819c8029c710905136f))
* **pytest_plugin:** strip ANSI codes from captured output files ([5ae7151](https://github.com/iloveitaly/structlog-config/commit/5ae7151861f8034e17dd59480d4222e6f8cf3e20))
* **pytest_plugin:** use artifact dir util, update output handling ([8092ba6](https://github.com/iloveitaly/structlog-config/commit/8092ba6146e2f7d71753d0e4eeb034e82aaa170e))


### Documentation

* add local.md placeholder file ([5eec0c8](https://github.com/iloveitaly/structlog-config/commit/5eec0c8ffd82829be8d82fd86ecaaaf189938e42))
* clarify fd-level and subprocess output capture usage ([05ef7d4](https://github.com/iloveitaly/structlog-config/commit/05ef7d4af481f7ce2b6de142cfe3f503836cc295))
* document exception hook for uncaught exception logging ([8344143](https://github.com/iloveitaly/structlog-config/commit/83441431350655270f585aafde26fc6e9a0b3a03))

## [0.10.0](https://github.com/iloveitaly/structlog-config/compare/v0.9.0...v0.10.0) (2026-02-06)


### Features

* add configure_logger finalization to prevent reinit ([da0123d](https://github.com/iloveitaly/structlog-config/commit/da0123d2a3b51a8d57c942fb86240447c7a18226))


### Bug Fixes

* disable structlog logger cache for testing scenarios ([c481cdd](https://github.com/iloveitaly/structlog-config/commit/c481cddcd8fd7c6e14315f24b575379cb13867d2))
* let's try to generate a build to test GHA permissions ([bd222fd](https://github.com/iloveitaly/structlog-config/commit/bd222fdf47ea55d866e7f39409c2620693a5a444))
* **logging:** handle PlaceHolder in loggerDict and clear handlers ([ad9a2fa](https://github.com/iloveitaly/structlog-config/commit/ad9a2fac6238b85c431ea85204b4ecf0ba7559f1))
* remove empty log call in configure_logger ([9889b45](https://github.com/iloveitaly/structlog-config/commit/9889b45ebc2332fc34bb075568b82700fe191554))
* remove warning for loggers without handlers ([642cf9e](https://github.com/iloveitaly/structlog-config/commit/642cf9e6776d8015f5032134a3cbf3ad92474b3d))


### Documentation

* document logger finalization with finalize_configuration option ([9c11374](https://github.com/iloveitaly/structlog-config/commit/9c11374b9cf8ab5730d727247bf65e7291e2dc96))

## [0.9.0](https://github.com/iloveitaly/structlog-config/compare/v0.8.0...v0.9.0) (2026-02-04)


### Features

* add global exception hook to log uncaught exceptions ([7fbdb59](https://github.com/iloveitaly/structlog-config/commit/7fbdb59ff7728c541f1147190c2649f43f5aeb58))
* add trace method to LoggerWithContext protocol ([2ea73b3](https://github.com/iloveitaly/structlog-config/commit/2ea73b357a557ccdf03bf3283d4db898c5a83de2))
* **trace:** add TRACE to structlog LEVEL_TO_NAME and patch output loggers ([59f5dd4](https://github.com/iloveitaly/structlog-config/commit/59f5dd4552db27368a49ee68fb8bbfd382f60d67))


### Bug Fixes

* **pytest_plugin:** ensure stdlib logging streams are redirected during capture ([5ba64a9](https://github.com/iloveitaly/structlog-config/commit/5ba64a91c68dbb4f2fc4780380430bbb53ffabdc))
* **pytest_plugin:** improve capture config errors and logging ([54789c3](https://github.com/iloveitaly/structlog-config/commit/54789c38a4595a71275ef0846a83ae264bbf165e))
* remove PYTHON_ENV and env auto-detect from configure_logger ([9bc900d](https://github.com/iloveitaly/structlog-config/commit/9bc900dcc77c07b9a5f876864466d600010e1488))
* use keyword argument for logger_name in get_logger ([80b79d2](https://github.com/iloveitaly/structlog-config/commit/80b79d2e9e3487546bc718e4160c115d8675f55e))


### Documentation

* add AGENT.md with coding and workflow guidelines ([0dc9e46](https://github.com/iloveitaly/structlog-config/commit/0dc9e4669c1033af4dbea79126945a6793c7e887))
* add CLAUDE.md and update readme generation prompt ([9bfd2fd](https://github.com/iloveitaly/structlog-config/commit/9bfd2fde09b3aa7d569ef8372e1aa800423330d7))
* add TODOs and sample pydantic settings for logging config ([276d25b](https://github.com/iloveitaly/structlog-config/commit/276d25ba4ad4009a3870fa18661981ebfd891078))
* update installation instructions for structlog-config ([882eb89](https://github.com/iloveitaly/structlog-config/commit/882eb8981c7fab6c09cc81950c7ddb3e92bb1c75))

## [0.8.0](https://github.com/iloveitaly/structlog-config/compare/v0.7.0...v0.8.0) (2026-01-20)


### Features

* add playground script for interactive logging setup ([c24621b](https://github.com/iloveitaly/structlog-config/commit/c24621b5c39637e0f09183e1628d6ee30a9a1a62))


### Bug Fixes

* gracefully fallback if beautiful_traceback is not used ([1a18e65](https://github.com/iloveitaly/structlog-config/commit/1a18e659f6efb63c1b036da9527108e962aa52d6))


### Documentation

* add MIT license to project ([83591cf](https://github.com/iloveitaly/structlog-config/commit/83591cfa6fcfd9a2477c38214525202847ec8763))

## [0.7.0](https://github.com/iloveitaly/structlog-config/compare/v0.6.0...v0.7.0) (2025-11-06)


### Features

* add custom formatter for whenever library ([#64](https://github.com/iloveitaly/structlog-config/issues/64)) ([0431812](https://github.com/iloveitaly/structlog-config/commit/04318127068ac1ce2e6c0b3572e02286d06f2d6f))
* rplace pretty_traceback with beautiful_traceback ([#66](https://github.com/iloveitaly/structlog-config/issues/66)) ([bb736bf](https://github.com/iloveitaly/structlog-config/commit/bb736bfe6ff34fb141eacc58c0d47b16912c04e1))

## [0.6.0](https://github.com/iloveitaly/structlog-config/compare/v0.5.0...v0.6.0) (2025-11-06)


### Features

* add minimal structlog-config usage example script ([0b6c2e6](https://github.com/iloveitaly/structlog-config/commit/0b6c2e6391d32d72f5b048e9b923b5df0b6e22dc))
* **examples:** add FastAPI structured logging and error demos ([3148a40](https://github.com/iloveitaly/structlog-config/commit/3148a407e65ee82e891c0474034896e70d4ec30e))
* **pytest_plugin:** support persistent logs dir and test coverage ([1212de9](https://github.com/iloveitaly/structlog-config/commit/1212de9132a6ed6c089b5ba7c5af2b63c515ca97))
* **pytest-plugin:** add per-test log capture and print on failure ([7315e0e](https://github.com/iloveitaly/structlog-config/commit/7315e0e561ff169c89c00ab1379579f3742717a6))


### Bug Fixes

* use fastapi-ipware for client IP extraction in logger ([137896f](https://github.com/iloveitaly/structlog-config/commit/137896fa3b213e67493f294dd201b0559cead731))


### Documentation

* add new coding rules, prompts, and instructions for dev workflow ([f233418](https://github.com/iloveitaly/structlog-config/commit/f233418f836ce2ea664b567b4df2f62aeed3e81b))
* add optional FastAPI dependency to README and pyproject.toml ([db54988](https://github.com/iloveitaly/structlog-config/commit/db54988cd60d653ce25d22449e67ae42a5e3a0f0))
* add pytest plugin section for capturing logs on failure ([936b968](https://github.com/iloveitaly/structlog-config/commit/936b968bce131803b2a50f417833e97050393d40))
* **pytest_plugin:** expand usage docs and clarify plugin behavior ([ff5db76](https://github.com/iloveitaly/structlog-config/commit/ff5db7649d88c61573a5421608b693afc35f1676))
* **trace:** document and clarify TRACE log level integration ([2d14a4d](https://github.com/iloveitaly/structlog-config/commit/2d14a4d78214729f570486020f59c9aea9525c05))

## [0.5.0](https://github.com/iloveitaly/structlog-config/compare/v0.4.2...v0.5.0) (2025-10-31)


### Features

* **levels:** add is_debug_level and improve level comparison ([e19c196](https://github.com/iloveitaly/structlog-config/commit/e19c1961fbef71791d7560fb07d4e20a2637ccb6))

## [0.4.2](https://github.com/iloveitaly/structlog-config/compare/v0.4.1...v0.4.2) (2025-09-26)


### Bug Fixes

* do not require fastapi in order to use this package ([3d5cb8f](https://github.com/iloveitaly/structlog-config/commit/3d5cb8f9de2907f89fce7cf8ac72773983ce933f))

## [0.4.1](https://github.com/iloveitaly/structlog-config/compare/v0.4.0...v0.4.1) (2025-09-24)


### Bug Fixes

* expose client_ip_from_request function in main package ([#47](https://github.com/iloveitaly/structlog-config/issues/47)) ([78cc727](https://github.com/iloveitaly/structlog-config/commit/78cc727099bea5682c445f42b034fe4b22b57ed4))
* remove unused get_client_addr function from fastapi_access_logger ([#46](https://github.com/iloveitaly/structlog-config/issues/46)) ([29060a2](https://github.com/iloveitaly/structlog-config/commit/29060a2983b06d35100744ca738df02647434e78))


### Documentation

* Add concise "JSON Logging for Production" documentation ([#45](https://github.com/iloveitaly/structlog-config/issues/45)) ([03cae6d](https://github.com/iloveitaly/structlog-config/commit/03cae6d40884f3040e531121e5653f4b36d257f2))

## [0.4.0](https://github.com/iloveitaly/structlog-config/compare/v0.3.0...v0.4.0) (2025-09-24)


### Features

* improved client IP extraction with ipware for FastAPI access logger ([#39](https://github.com/iloveitaly/structlog-config/issues/39)) ([facdd36](https://github.com/iloveitaly/structlog-config/commit/facdd360d591e66156c530b287cefc6c90a913be))

## [0.3.0](https://github.com/iloveitaly/structlog-config/compare/v0.2.0...v0.3.0) (2025-09-08)


### Features

* suppress noisy stripe info logs in stdlib config ([163ac57](https://github.com/iloveitaly/structlog-config/commit/163ac57a02b05d6c3fc07b58dbe0756809ff55b2))


### Bug Fixes

* improve static asset detection for image and icon files ([421d2e3](https://github.com/iloveitaly/structlog-config/commit/421d2e303aa174b5aa4a9f92c066e8b05fd89ad8))


### Documentation

* better usage docs ([ccc585e](https://github.com/iloveitaly/structlog-config/commit/ccc585e7e31187700892489e33a7edc7535aefb6))
* explain custom TRACE logging level and usage ([aa8afb3](https://github.com/iloveitaly/structlog-config/commit/aa8afb33e14d808db75c74a7c8f982f6ca670558))
* readme typo ([806256d](https://github.com/iloveitaly/structlog-config/commit/806256d1ee92cce870e1f8669686d05683a1dfb4))

## [0.2.0](https://github.com/iloveitaly/structlog-config/compare/v0.1.0...v0.2.0) (2025-08-05)


### Features

* add custom TRACE log level and logger extension ([73e0551](https://github.com/iloveitaly/structlog-config/commit/73e05513c24e8ffe986105753a9a8d4ae5f5f496))
* call setup_trace in configure_logger to enable tracing ([85ee622](https://github.com/iloveitaly/structlog-config/commit/85ee622ad5647c7a97032f79cb12cee9ab6bcac1))
* global level override always set on std loggers, override static overrides if lower ([a7b66ea](https://github.com/iloveitaly/structlog-config/commit/a7b66ea626829b36a46ad4f73a4f1eb5bd12ca86))
* patch structlog to support custom trace log level ([35c1dca](https://github.com/iloveitaly/structlog-config/commit/35c1dca852b1d746d3538d5082d7f5a25bedc056))


### Bug Fixes

* ensure TRACE log level is properly registered and utilized in logger ([87dc788](https://github.com/iloveitaly/structlog-config/commit/87dc788c661bff5daa7d6ed5416cdc0a98322278))
* include .js.map in static asset request detection ([ff9bb4a](https://github.com/iloveitaly/structlog-config/commit/ff9bb4a6c9cd8bde1e9989399eeb2b4efc7d334a))


### Documentation

* clarify description of PYTHONASYNCIODEBUG constant ([2e2e0e9](https://github.com/iloveitaly/structlog-config/commit/2e2e0e9c07bfe80a0ba3e3d8b7278b76619cefa4))
* ipython logging adjustment ([1990a7c](https://github.com/iloveitaly/structlog-config/commit/1990a7cc130c4e30256a19caf8079a1697d137b8))
* update README with detailed logging setup instructions ([746fb8f](https://github.com/iloveitaly/structlog-config/commit/746fb8f64b542c74041141d787b62ff084b10805))

## 0.1.0 (2025-04-14)


### Features

* add PathPrettifier for structlog path formatting ([b54bc58](https://github.com/iloveitaly/structlog-config/commit/b54bc58ef5d896675a69d809704829b3976763b7))
* add RenameField processor for log key renaming ([a07bf36](https://github.com/iloveitaly/structlog-config/commit/a07bf363aa97631978c141c7385932f76ac30398))
* add structured access logging for FastAPI requests ([37d506d](https://github.com/iloveitaly/structlog-config/commit/37d506dec89fc9c0de6a548371724c2342c0bafc))
* allow loggers to be configured from environment variables ([417acf1](https://github.com/iloveitaly/structlog-config/commit/417acf1b9f5c0219191486c26ccdf6959956f329))
* configure loggers via env variables in env_config.py ([2b920c4](https://github.com/iloveitaly/structlog-config/commit/2b920c4b0c373aabcb6b7d31503205268308ed83))
* debug log static asset requests in FastAPI logger ([d8e5ee0](https://github.com/iloveitaly/structlog-config/commit/d8e5ee01af6b4ad5027010bf459fddf55263c8fc))
* determine which optional packages are installed ([7e062e2](https://github.com/iloveitaly/structlog-config/commit/7e062e2a50902ce53295730d8ad69faa387b1997))
* improve CI workflow and project setup ([2338dd0](https://github.com/iloveitaly/structlog-config/commit/2338dd06ed1c044123a11f5cc08278130da31d21))
* update logger config for testing and add is_pytest function ([fe579ca](https://github.com/iloveitaly/structlog-config/commit/fe579ca8c0210934ca7d85294b6d3b5a1d567c68))


### Bug Fixes

* dynamically pull the LOG_LEVEL from env for testing ([0cceb7c](https://github.com/iloveitaly/structlog-config/commit/0cceb7c541bd3f2d03ccf71392ee56ba5ae7f0bd))
* ensure copier uses current HEAD for updates ([20b9f9d](https://github.com/iloveitaly/structlog-config/commit/20b9f9d64f7c09d22d149162af332954cad5d070))


### Documentation

* add comments to middleware and formatter functions ([bf43006](https://github.com/iloveitaly/structlog-config/commit/bf43006ad538aa9e369c9a9fa251161feee0ea77))
* add FastAPI access logger section to README.md ([93c6d98](https://github.com/iloveitaly/structlog-config/commit/93c6d98e5441f6f4c5e69dc9c618dfcfb556e7f4))
* elaborate on FastAPI Access Logger usage and benefits ([aa4223e](https://github.com/iloveitaly/structlog-config/commit/aa4223e9db3726d5c12e699116ab84063103765b))
* update project description and keywords in pyproject.toml ([6424d8a](https://github.com/iloveitaly/structlog-config/commit/6424d8a440d474a8feb4c8ddff322b2e17241126))
