- `faostat_list_areas`, `faostat_list_elements` and `faostat_list_items` leave with
  xippios-faostat 0.4.0, whose `faostat_list_codes` takes their place, so a config whose
  `include` or `exclude` names `list_areas`, `list_elements` or `list_items` for `faostat`
  stops the host with exit status 2. The changelogs of xippios-cashctrl 0.7.0,
  xippios-comtrade 0.5.0, xippios-eurostat 0.5.0, xippios-faostat 0.4.0, xippios-google-mail
  0.4.0, xippios-usda-esr 0.5.0, xippios-usda-nass 0.5.0, xippios-usda-psd 0.6.0 and xippios-x
  0.4.0 hold a `Breaking` group at their tags, while those of xippios-usda-esmis 0.4.1,
  xippios-usda-gats 0.4.1 and xippios-usda-wasde 0.3.1 hold none, and those three refuse
  nothing they answered before. The nine groups refuse calls answered before, such as a
  `fiscal_period_id` that `list_fiscal_periods` lacks in cashctrl, a product code that its
  classification lacks in comtrade, `page_number` without `page_size` in faostat, more than 500
  recipients in google-mail, a `commodity_desc` that its list lacks in usda-nass, a series past
  the newest market year released in usda-psd and the posts of a protected user or a private
  List in x, and change answers, such as snake_case keys for cashctrl's bank accounts and
  allocations, a page with its token from google-mail's search, the empty list and a note for
  a market year without data in usda-esr and other errors for an unknown codelist or a filter
  that is no dimension in eurostat.
  (https://github.com/xippios/xippios-mcp/issues/60,
  https://github.com/xippios/xippios-mcp/issues/61,
  https://github.com/xippios/sdk-cashctrl/blob/v0.7.0/CHANGELOG.md,
  https://github.com/xippios/sdk-comtrade/blob/v0.5.0/CHANGELOG.md,
  https://github.com/xippios/sdk-eurostat/blob/v0.5.0/CHANGELOG.md,
  https://github.com/xippios/sdk-faostat/blob/v0.4.0/CHANGELOG.md,
  https://github.com/xippios/sdk-google-mail/blob/v0.4.0/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-esr/blob/v0.5.0/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-nass/blob/v0.5.0/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-psd/blob/v0.6.0/CHANGELOG.md,
  https://github.com/xippios/sdk-x/blob/v0.4.0/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-esmis/blob/v0.4.1/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-gats/blob/v0.4.1/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-wasde/blob/v0.3.1/CHANGELOG.md,
  https://github.com/xippios/sdk-core/issues/657)
