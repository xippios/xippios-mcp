- Each extra, `all` and the image install the sources' feature releases, so the host serves
  139 read and 25 write tools where 0.3.0 served 114 and 19. xippios-comtrade 0.5.0 adds 8
  tools, xippios-x 0.4.0 6, xippios-google-mail 0.4.0 4 read and 6 write, xippios-eurostat
  0.5.0 3, xippios-usda-esmis 0.4.1 2, xippios-usda-nass 0.5.0 and xippios-usda-wasde 0.3.1
  one each, and xippios-faostat 0.4.0 three in place of the three that leave. With
  xippios-comtrade 0.5.0, `comtrade_get_data` takes up to 24 periods, where it took 12, sent
  in calls of 12 with at most 5 requests in all, as `xippios-comtrade-mcp` serves it without
  `--split-periods`.
  (https://github.com/xippios/xippios-mcp/issues/61)
