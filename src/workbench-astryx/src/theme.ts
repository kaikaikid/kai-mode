// 框架阶段先用 astryx 官方 neutral 主题；kai 主题（accent=#96702A）等页面迁入后再从 ui/tokens.css 派生。
import {neutralTheme} from '@astryxdesign/theme-neutral/built';
import '@astryxdesign/theme-neutral/theme.css';
import '@astryxdesign/theme-neutral/fonts.css';

export const kaiTheme = neutralTheme;
