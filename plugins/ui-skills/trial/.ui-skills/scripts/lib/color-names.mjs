// The color names of CSS, found only where a color goes: "tan" is also a grid area, "red" a class.
const NAMES = `
  aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood
  cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray
  darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen
  darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue
  firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew
  hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan
  lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue
  lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine
  mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise
  mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange
  orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum
  powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna
  silver skyblue slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet
  wheat white whitesmoke yellow yellowgreen
`.trim().split(/\s+/)

const NAME = new RegExp(`(?<![\\w./-])(?:${NAMES.join('|')})(?![\\w-])`, 'gi')
const COLOR_DECLARATION = /(?<=^|[{;}\s])(--(?![\w-]*(?:font|family|area|grid|animation|layer|name))[\w-]+|(?![a-z-]*mask)[a-z-]*(?:color|background|border|outline|shadow|fill|stroke|image|filter|decoration|rule|emphasis|initial-value)[a-z-]*)\s*:([^;{}]*)(?=[;}]|$)/gi
const STRING = /"(?:[^"\\\n]|\\[\s\S])*"|'(?:[^'\\\n]|\\[\s\S])*'/g
const NOT_COLORS = /url\([^)]*\)|var\(\s*--[\w-]+/gi
const blank = (s) => ' '.repeat(s.length)

/** Color names used as values in a style sheet without comments, as matches: the name and its index. */
export function namedColors(sheet) {
  const css = sheet.replace(STRING, blank)
  const out = []
  for (const m of css.matchAll(COLOR_DECLARATION)) {
    const start = m.index + m[0].length - m[2].length
    const value = m[2].replace(NOT_COLORS, blank)
    for (const name of value.matchAll(NAME)) out.push({ 0: name[0], index: start + name.index })
  }
  return out
}
