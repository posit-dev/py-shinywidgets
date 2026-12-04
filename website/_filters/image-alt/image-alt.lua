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
