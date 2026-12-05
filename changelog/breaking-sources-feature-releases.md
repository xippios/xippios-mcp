- `faostat_list_areas`, `faostat_list_elements` and `faostat_list_items` leave with
  xippios-faostat 0.4.0, whose `faostat_list_codes` takes their place, so a config whose
  `include` or `exclude` names `list_areas`, `list_elements` or `list_items` for `faostat`
  stops the host with exit status 2. Each floor refuses calls that its source answered before,
  which the source's changelog lists under `Breaking`: in xippios-cashctrl 0.7.0 a
  `fiscal_period_id` that `list_fiscal_periods` lacks, in xippios-comtrade 0.5.0 a product
  code that its classification lacks, in xippios-faostat 0.4.0 `page_number` without
  `page_size`, in xippios-google-mail 0.4.0 more than 500 recipients, in xippios-usda-nass
  0.5.0 a `commodity_desc` that its list lacks, in xippios-usda-psd 0.6.0 a series past the
  newest market year released and in xippios-x 0.4.0 the posts of a protected user or a
  private List, among others. Some answers change as well: xippios-cashctrl 0.7.0 gives bank
  accounts and allocations under snake_case keys, xippios-google-mail 0.4.0's search answers a
  page with its token, xippios-usda-esr 0.5.0 answers a market year without data with the
  empty list and a note where it refused it, and xippios-eurostat 0.5.0 refuses an unknown
  codelist and a filter that is no dimension with other errors.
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
  https://github.com/xippios/sdk-core/issues/657)
