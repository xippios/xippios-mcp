- `xippios-mcp[comtrade]`, `[eurostat]`, `[google-mail]`, `[usda-esmis]`, `[usda-gats]`,
  `[usda-nass]`, `[usda-psd]`, `[usda-wasde]` and `[x]` install the nine sources of the family
  that 0.2.0 had no extra for, each from its first release on core 0.5, beside `[cashctrl]`,
  `[faostat]` and `[usda-esr]`, whose lower bounds stay. `all` installs the twelve, and so does
  the image, at the versions that `uv.lock` pins. Both servers of sdk-google-mail are held to
  loopback, so `--http` serves an `auth = "none"` endpoint that names `google-mail` or
  `google-mail:write`, a group among them, on a loopback `--host` only unless it sets
  `allow_remote = true`.
  (https://github.com/xippios/xippios-mcp/issues/55)
