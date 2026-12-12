# Changelog

## [0.1.0](https://github.com/ReachTechnologies-inside/reatch-python/compare/v0.1.0...v0.1.0) (2026-12-12)


### Features

* configuration, typed errors, retry decision and conversion ([87d63e4](https://github.com/ReachTechnologies-inside/reatch-python/commit/87d63e4376128aededa2a4db46f6bf375129f973))
* conformance harness for both clients ([d2640b7](https://github.com/ReachTechnologies-inside/reatch-python/commit/d2640b7cb17703741a19d22f5741e675166d3e07))
* Django email backend (reatch[django]) ([15273a3](https://github.com/ReachTechnologies-inside/reatch-python/commit/15273a39b2c927bbc24e8e545714057509f3b91d))
* HTTP core, clients, pagination; sync code derived from async ([7bf6275](https://github.com/ReachTechnologies-inside/reatch-python/commit/7bf62754893ec261839d5eb5f8a5c7ac4a547cf1))
* known_event narrows verify's result ([4dafec3](https://github.com/ReachTechnologies-inside/reatch-python/commit/4dafec344da37146f2ede8e8fbb0f774821416b0))
* path ids are positional-only; webhooks.verify returns UnknownWebhookEvent for unknown types ([4949e05](https://github.com/ReachTechnologies-inside/reatch-python/commit/4949e057dfd9f44e5507aeabc83f98c0bea05d28))
* resources, with_response, webhook verification, module-level style ([cc91786](https://github.com/ReachTechnologies-inside/reatch-python/commit/cc91786598780ac808d1dc52898a35af16c15574))
* scaffold, pinned API document and generator ([a230694](https://github.com/ReachTechnologies-inside/reatch-python/commit/a23069447c822443b36701240b8a177021f6bd39))
* webhook delivery payloads may be of an unknown event type; known_event is total ([7a94cbe](https://github.com/ReachTechnologies-inside/reatch-python/commit/7a94cbe91b5dc454db53bf2c33a0137b5111117a))


### Bug Fixes

* a page keeps its list envelope (object and unknown fields) ([051cc8c](https://github.com/ReachTechnologies-inside/reatch-python/commit/051cc8cbffbf55434649f011acc7a71933841717))
* bound webhook-timestamp before int(); name attempts.list path arg webhook_id ([bfb0907](https://github.com/ReachTechnologies-inside/reatch-python/commit/bfb0907c94c4c1d1c96a4b3db3d9fcc2ca7012a0))
* Django backend: rfc822 attachment content, unsupported disposition refused ([b88bd3e](https://github.com/ReachTechnologies-inside/reatch-python/commit/b88bd3e90cb1f5a8afe20ab46f5b5d28a0a756a7))
* final review fixes: Django lazy strings and inline parts, errors, Retry-After ([1b7e307](https://github.com/ReachTechnologies-inside/reatch-python/commit/1b7e3079e2e03c4fcf34d8810fe1a12dfe12c9cb))
* satisfy mypy on the rfc822 attachment bytes ([e21bdfd](https://github.com/ReachTechnologies-inside/reatch-python/commit/e21bdfdc399664eada6820a7c856ea4eb31ed064))


### Documentation

* link docs.reatch.eu ([2879a1c](https://github.com/ReachTechnologies-inside/reatch-python/commit/2879a1c55abe3ed5498d93dc29a1c61d4de16adf))
* README examples use the reserved acme.example domain ([bc9b60a](https://github.com/ReachTechnologies-inside/reatch-python/commit/bc9b60ab16c93a27070789cafe24cb260f2451c7))
