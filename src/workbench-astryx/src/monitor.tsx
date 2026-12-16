// 右监视器：只放当前页的补充信息（来源、artifact id、说明、注意事项）。
// 没有补充信息的页不显示监视器；有内容时才默认展开。
// 三栏规范见 docs/governance/domains/design-ui/rules/006-workbench-three-column-layout.md。
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {Divider} from '@astryxdesign/core/Divider';
import {pageInfo} from './nav';
import type {NavEntry} from './nav';

export interface MonitorProps {
  page: NavEntry | null;
}

export function Monitor({page}: MonitorProps) {
  const rows = pageInfo(page);
  if (rows.length === 0) return null;

  return (
    <aside className="wb-monitor" aria-label="补充信息">
      <VStack gap={2} padding={3} isScrollable>
        <Heading level={2}>{page?.label ?? '补充信息'}</Heading>
        <Divider />
        {rows.map((row) => (
          <VStack key={row.label} gap={0.5}>
            <Text type="supporting">{row.label}</Text>
            <Text>{row.value}</Text>
          </VStack>
        ))}
      </VStack>
    </aside>
  );
}
