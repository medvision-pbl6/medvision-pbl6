type Point = readonly number[]
// The team resizes the complete source image with OpenCV's half-pixel convention.
// Map PNG pixel boundaries, not pixel centres, to Cornerstone's original index space.
export function heatmapTransform(width: number, height: number, mapWidth: number, mapHeight: number,
  toCanvas: (x: number, y: number) => Point): number[] {
  const origin = toCanvas(-0.5, -0.5)
  const right = toCanvas(width - 0.5, -0.5)
  const bottom = toCanvas(-0.5, height - 0.5)
  return [(right[0]-origin[0])/mapWidth, (right[1]-origin[1])/mapWidth,
    (bottom[0]-origin[0])/mapHeight, (bottom[1]-origin[1])/mapHeight, origin[0], origin[1]]
}
