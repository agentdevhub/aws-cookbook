-- Pandoc Lua filter for EPUB3: mirrors pdf-book-exporter's hugo.lua semantics.

local CALLOUT_LABELS = {
  note = "注意",
  info = "说明",
  tip = "提示",
  success = "提示",
  warning = "注意",
  caution = "警告",
  danger = "警告",
  important = "重要",
}

function Div(div)
  if div.classes:includes("callout") then
    local kind = (div.attributes["type"] or "note"):lower()
    local title = div.attributes["title"]
    if not title or title == "" then
      title = CALLOUT_LABELS[kind] or "说明"
    end
    local blocks = pandoc.List()
    blocks:insert(pandoc.Div(
      { pandoc.Para({ pandoc.Strong({ pandoc.Str(title) }) }) },
      pandoc.Attr("", { "callout-title" })
    ))
    blocks:extend(div.content)
    return pandoc.Div(blocks, pandoc.Attr("", { "callout", "callout-" .. kind }))
  end

  if div.classes:includes("table-title") then
    local title = div.attributes["title"] or ""
    for i, block in ipairs(div.content) do
      if block.t == "Table" and title ~= "" then
        local caption = pandoc.read(title, "commonmark").blocks
        block.caption = pandoc.Caption(caption)
        div.content[i] = block
      end
    end
    return div.content
  end
end

local function task_marker(inlines)
  local first = inlines[1]
  if not first or first.t ~= "Str" then return nil, 0 end
  if first.text == "[x]" or first.text == "[X]" or first.text == "\u{2612}" then return true, 1 end
  if first.text == "\u{2610}" then return false, 1 end
  if first.text == "[" and inlines[2] and inlines[2].t == "Space"
      and inlines[3] and inlines[3].t == "Str" and inlines[3].text == "]" then
    return false, 3
  end
  return nil, 0
end

function BulletList(list)
  for _, item in ipairs(list.content) do
    local block = item[1]
    if block and (block.t == "Plain" or block.t == "Para") then
      local checked, consumed = task_marker(block.content)
      if checked ~= nil then
        for _ = 1, consumed do block.content:remove(1) end
        if block.content[1] and block.content[1].t == "Space" then block.content:remove(1) end
        block.content:insert(1, pandoc.Str(checked and "☑ " or "☐ "))
      end
    end
  end
  return list
end

function CodeBlock(block)
  if block.classes[1] == "mermaid" then
    block.classes[1] = "text"
  end
  return block
end
