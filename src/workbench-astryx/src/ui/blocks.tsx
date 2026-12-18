// 共享页面骨架：所有页只用这套区块，页面不许自带导航或外壳。
// 设计约定见 docs/governance/domains/design-ui/rules/006-workbench-three-column-layout.md。
import type {ReactNode} from 'react';
import {Card} from '@astryxdesign/core/Card';
import {CodeBlock} from '@astryxdesign/core/CodeBlock';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {Heading} from '@astryxdesign/core/Heading';
import {HStack} from '@astryxdesign/core/HStack';
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';

export function PageHeader({
  title,
  lede,
  meta,
}: {
  title: string;
  lede?: ReactNode;
  meta?: ReactNode;
}) {
  return (
    <VStack gap={1} className="wb-page-header">
      <Heading level={1}>{title}</Heading>
      {lede && <Text type="large" color="secondary">{lede}</Text>}
      {meta && <Text type="supporting">{meta}</Text>}
    </VStack>
  );
}

// 合并页里的第二段：同一页承接两件旧页内容时，第二段用二级标题，不再起第二个 H1。
export function SubHeader({title, lede}: {title: string; lede?: ReactNode}) {
  return (
    <VStack gap={1}>
      <Heading level={2}>{title}</Heading>
      {lede && <Text color="secondary">{lede}</Text>}
    </VStack>
  );
}

// 页题：独立页用 H1（PageHeader），合并页里的段落用 H2（SubHeader）。
export function PageTitle({
  title,
  lede,
  meta,
  embedded = false,
}: {
  title: string;
  lede?: ReactNode;
  meta?: ReactNode;
  embedded?: boolean;
}) {
  if (embedded) return <SubHeader title={title} lede={lede} />;
  return <PageHeader title={title} lede={lede} meta={meta} />;
}

export function Section({
  title,
  description,
  children,
  id,
}: {
  title: string;
  description?: ReactNode;
  children: ReactNode;
  id?: string;
}) {
  return (
    <section className="wb-section" id={id}>
      <VStack gap={2}>
        <Heading level={2}>{title}</Heading>
        {description && <Text color="secondary">{description}</Text>}
        {children}
      </VStack>
    </section>
  );
}

export function Note({
  status,
  title,
  children,
}: {
  status: 'info' | 'warning' | 'error' | 'success';
  title: string;
  children?: ReactNode;
}) {
  const tone = status === 'info' ? '' : ` wb-note--${status}`;
  return (
    <div className={`wb-note${tone}`}>
      <VStack gap={1}>
        <Text weight="semibold">{title}</Text>
        {children && <Text color="secondary">{children}</Text>}
      </VStack>
    </div>
  );
}

export function Figure({label, children}: {label: string; children: ReactNode}) {
  return (
    <figure className="wb-figure" aria-label={label}>
      {children}
    </figure>
  );
}

export function KeyValue({rows}: {rows: {label: string; value: ReactNode}[]}) {
  return (
    <Card>
      <VStack gap={2}>
        {rows.map((row) => (
          <HStack key={row.label} gap={3} vAlign="start">
            <VStack width={140}>
              <Text weight="semibold">{row.label}</Text>
            </VStack>
            <Text>{row.value}</Text>
          </HStack>
        ))}
      </VStack>
    </Card>
  );
}

export function Steps({items}: {items: {title: string; body?: ReactNode}[]}) {
  return (
    <VStack gap={2}>
      {items.map((item, index) => (
        <HStack key={item.title} gap={2} vAlign="start">
          <VStack width={20}>
            <Text weight="bold" color="accent">
              {index + 1}
            </Text>
          </VStack>
          <VStack gap={0.5}>
            <Text weight="semibold">{item.title}</Text>
            {item.body && <Text color="secondary">{item.body}</Text>}
          </VStack>
        </HStack>
      ))}
    </VStack>
  );
}

export function CodeSample({code, language = 'plaintext'}: {code: string; language?: string}) {
  return <CodeBlock code={code} language={language} />;
}

export function Faq({question, children}: {question: string; children: ReactNode}) {
  return (
    <Collapsible trigger={<Text weight="semibold">{question}</Text>} defaultIsOpen={false}>
      <VStack gap={1}>{children}</VStack>
    </Collapsible>
  );
}

export function EntryCard({
  title,
  description,
  href,
  action = '打开',
}: {
  title: string;
  description: ReactNode;
  href: string;
  action?: string;
}) {
  return (
    <Card>
      <VStack gap={1}>
        <Text weight="semibold">{title}</Text>
        <Text color="secondary">{description}</Text>
        <Link href={href} target="_blank" rel="noopener">
          {action}
        </Link>
      </VStack>
    </Card>
  );
}

export function Bullets({items}: {items: ReactNode[]}) {
  return (
    <VStack gap={1} className="wb-bullets">
      {items.map((item, index) => (
        <HStack gap={2} vAlign="start" key={index}>
          <Text color="secondary">·</Text>
          <Text>{item}</Text>
        </HStack>
      ))}
    </VStack>
  );
}

export function MiniTable({head, rows}: {head: string[]; rows: ReactNode[][]}) {
  return (
    <div className="wb-table-wrap">
      <table className="wb-table">
        <thead>
          <tr>
            {head.map((cell, cellIndex) => (
              <th key={cellIndex}>{cell}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index}>
              {row.map((cell, cellIndex) => (
                <td key={cellIndex}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
