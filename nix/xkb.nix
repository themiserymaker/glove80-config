# The host keyboard layout this firmware expects.
#
# The firmware lays out the alphas itself and sends US keycodes; its Umlaut
# layer sends AltGr+q/p/y/s, which `altgr-intl` turns into ä/ö/ü/ß. Without
# AltGr the variant types exactly like plain US.
{
  layout = "us";
  variant = "altgr-intl";
}
