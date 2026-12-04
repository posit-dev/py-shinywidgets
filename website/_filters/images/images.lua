-- A standalone image's ![text](src) text is alt text for screen readers, not a visible
-- caption. Pandoc would otherwise wrap the image in a figure captioned with that text.
function Figure(fig)
  if #fig.content == 1 and #fig.content[1].content == 1 then
    local img = fig.content[1].content[1]
    if img.t == "Image" then
      img.attributes["fig-alt"] = pandoc.utils.stringify(img.caption)
      img.caption = {}
      return pandoc.Para({ img })
    end
  end
end

-- Back-to-back images (one per line, e.g. before/after an interaction) become tabs,
-- each labeled with its image's text, so readers flip between them in place.
function Para(para)
  local images = {}
  for _, el in ipairs(para.content) do
    if el.t == "Image" then
      table.insert(images, el)
    elseif el.t ~= "SoftBreak" and el.t ~= "Space" then
      return nil
    end
  end
  if #images < 2 then
    return nil
  end
  local tabs = pandoc.List()
  for _, img in ipairs(images) do
    local label = pandoc.utils.stringify(img.caption)
    img.attributes["fig-alt"] = label
    img.caption = {}
    tabs:insert(quarto.Tab({ title = label, content = pandoc.Blocks({ pandoc.Para({ img }) }) }))
  end
  return quarto.Tabset({ tabs = tabs })
end
