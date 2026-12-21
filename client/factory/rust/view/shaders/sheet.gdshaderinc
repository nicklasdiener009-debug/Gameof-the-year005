#ifdef TEXTURED
uniform sampler2D sheet_colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sheet_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sheet_orm : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D sheet_glow : source_color, hint_default_black, filter_linear_mipmap, repeat_enable;
#endif
