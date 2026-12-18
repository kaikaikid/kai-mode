// E2（#151）主题/令牌收口（不动视觉）：
// - kai 自定义样式的唯一真源是 src/global.css 的 :root --wb-* 令牌（纸张/墨色/赭色强调/字号/间距）。
// - astryx 组件库用官方 neutralTheme 作组件基底（字体与组件令牌），kaiTheme 不做任何覆盖，
//   因此不存在第二套 kai 色值真源；
// - 将来若要把组件 accent 换成 kai 赭色（#96702a），派生点只有这一处：从 --wb-accent 取值
//   覆盖 neutralTheme 的 accent 相关令牌，届时须单开视觉验收，不在本票范围。
import {neutralTheme} from '@astryxdesign/theme-neutral/built';
import '@astryxdesign/theme-neutral/theme.css';
import '@astryxdesign/theme-neutral/fonts.css';

export const kaiTheme = neutralTheme;
