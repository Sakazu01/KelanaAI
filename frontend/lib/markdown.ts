// Just enough Markdown to render what amazon.nova-lite-v1:0 actually emits in
// chat: ATX headings, unordered / ordered lists, horizontal rules, paragraphs.
// Inline emphasis (**bold**, *italic*, `code`) is handled in the component.
// No tables, no nested lists, no code fences - the ```trip block is stripped
// upstream by parseTripProposal before this ever runs.

export type Block =
  | { type: "heading"; level: number; text: string }
  | { type: "ul"; items: string[] }
  | { type: "ol"; items: string[]; start?: number }
  | { type: "hr" }
  | { type: "p"; text: string };

const HEADING = /^(#{1,6})\s+(.*)$/;
const HR = /^\s*-{3,}\s*$/;
const UL = /^\s*[-*]\s+/;
const OL = /^\s*\d+\.\s+/;

function startsBlock(line: string): boolean {
  return HEADING.test(line) || HR.test(line) || UL.test(line) || OL.test(line);
}

export function parseBlocks(markdown: string): Block[] {
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  const blocks: Block[] = [];
  let i = 0;

  const collectList = (re: RegExp): string[] => {
    const items: string[] = [];
    while (i < lines.length && re.test(lines[i])) {
      items.push(lines[i].replace(re, "").trim());
      i++;
    }
    return items;
  };

  while (i < lines.length) {
    const line = lines[i];

    if (!line.trim()) {
      i++;
      continue;
    }

    const heading = line.match(HEADING);
    if (heading) {
      blocks.push({ type: "heading", level: heading[1].length, text: heading[2].trim() });
      i++;
      continue;
    }

    if (HR.test(line)) {
      blocks.push({ type: "hr" });
      i++;
      continue;
    }

    if (UL.test(line)) {
      blocks.push({ type: "ul", items: collectList(UL) });
      continue;
    }

    if (OL.test(line)) {
      // A list broken by a blank line or a sub-list keeps the numbers the model wrote.
      const start = parseInt(line, 10);
      blocks.push({ type: "ol", items: collectList(OL), ...(start > 1 && { start }) });
      continue;
    }

    const para: string[] = [];
    while (i < lines.length && lines[i].trim() && !startsBlock(lines[i])) {
      para.push(lines[i].trim());
      i++;
    }
    blocks.push({ type: "p", text: para.join(" ") });
  }

  return blocks;
}
