export function verifyDrawerProbe(probe, label) {
  const { region, dialog } = probe
  const tolerance = 2
  const detail = `${label}: ${JSON.stringify(probe)}`
  if (dialog.top < -tolerance || dialog.bottom > probe.viewportHeight + tolerance
    || dialog.left < -tolerance || dialog.right > dialog.viewportWidth + tolerance) {
    throw new Error(`${label} dialog must be inside the viewport: ${detail}`)
  }
  if (region.left < dialog.left - tolerance || region.right > dialog.right + tolerance) {
    throw new Error(`${label} region must be inside the dialog horizontally: ${detail}`)
  }

  const atScrollTopTop = region.top + probe.dialogScrollTop
  const scrollRequired = region.height > dialog.height + tolerance
    || atScrollTopTop < dialog.top - tolerance
    || atScrollTopTop + region.height > dialog.bottom + tolerance
  const visibleLeft = Math.max(region.left, dialog.left)
  const visibleTop = Math.max(region.top, dialog.top)
  const visibleRight = Math.min(region.right, dialog.right)
  const visibleBottom = Math.min(region.bottom, dialog.bottom)
  const visibleWidth = Math.max(0, visibleRight - visibleLeft)
  const visibleHeight = Math.max(0, visibleBottom - visibleTop)
  if (visibleWidth < region.width - tolerance
    || visibleHeight < Math.min(region.height, dialog.height) - tolerance) {
    throw new Error(`${label} region lacks the expected visible intersection: ${detail}`)
  }
  if (scrollRequired ? probe.dialogScrollTop <= 0 : probe.dialogScrollTop !== 0) {
    throw new Error(`${label} has an unexpected drawer scroll position: ${detail}`)
  }
  return { visibleWidth, visibleHeight, scrollRequired }
}
