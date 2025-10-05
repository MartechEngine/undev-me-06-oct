# Marketing Website UI Style Guide (/backup)

## Color Scheme

### Dark Mode (Default)
- **Background**: `224 71% 4%` (deep navy blue)
- **Foreground**: `210 40% 98%` (off-white)
- **Primary**: `180 100% 35%` (cyan/teal) - Main brand color
- **Primary Foreground**: `210 40% 98%`
- **Card**: `224 71% 6%`
- **Card Foreground**: `210 40% 98%`
- **Popover**: `224 71% 5%`
- **Secondary**: `217.2 32.6% 17.5%` (dark blue-gray)
- **Muted**: `223 47% 11%` (darker blue)
- **Muted Foreground**: `215 20.2% 65.1%` (light gray)
- **Accent**: `224 71% 4%`
- **Destructive**: `0 84.2% 60.2%` (red)
- **Border**: `217.2 32.6% 17.5%`
- **Input**: `217.2 32.6% 17.5%`
- **Ring**: `180 100% 35%` (cyan/teal)

### Light Mode
- **Background**: `0 0% 100%` (white)
- **Foreground**: `224 71% 4%` (dark navy)
- **Primary**: `180 100% 30%` (darker cyan/teal)
- **Primary Foreground**: `0 0% 100%`
- **Card**: `0 0% 100%`
- **Secondary**: `220 14.3% 95.9%` (light gray)
- **Muted**: `220 14.3% 95.9%`
- **Muted Foreground**: `225 14% 34%` (dark gray)
- **Border**: `220 13% 91%`
- **Ring**: `180 100% 30%`

### Gradient System
**Teal Smooth Gradient** (sRGB fallback):
```css
linear-gradient(100deg,
  #00d1ff 0%,   /* electric blue */
  #22d3ee 20%,  /* cyan-400 */
  #06b6d4 42%,  /* cyan-500 */
  #14b8a6 68%,  /* teal-500 */
  #10b981 100%  /* emerald-500 */
)
```

**OKLCH version** (modern browsers):
```css
linear-gradient(100deg,
  oklch(0.88 0.15 240) 0%,
  oklch(0.86 0.15 225) 22%,
  oklch(0.84 0.13 210) 46%,
  oklch(0.82 0.14 196) 72%,
  oklch(0.80 0.14 180) 100%
)
```

## Border Radius
- **Default**: `0.75rem` (12px)
- **Large**: `var(--radius)` = 0.75rem
- **Medium**: `calc(var(--radius) - 2px)` = 10px
- **Small**: `calc(var(--radius) - 4px)` = 8px

## Glass Effects

### Glass Card
**Dark Mode:**
- Backdrop blur: `12px` (hover: `16px`)
- Background: `white/5` (hover: `white/10`)
- Border: `white/10` (hover: `white/20`)
- Shadow: `0 4px 20px -2px rgba(0,0,0,0.4), 0 0 10px 1px rgba(0,255,255,0.05)`
- Hover shadow: `0 6px 25px -3px rgba(0,0,0,0.5), 0 0 15px 2px rgba(0,255,255,0.1)`

**Light Mode:**
- Backdrop blur: `12px` (hover: `16px`)
- Background: `black/5` (hover: `black/10`)
- Border: `black/10` (hover: `black/20`)
- Shadow: `0 4px 20px -2px rgba(0,0,0,0.1), 0 0 10px 1px rgba(0,180,180,0.05)`

### Glass Nav
- Backdrop blur: `0px` mobile, `24px` desktop
- Background: `hsl(var(--card))`
- Shadow: `0 4px 20px -2px rgba(0,0,0,0.3)` dark, `rgba(0,0,0,0.1)` light

### Glass Button
- Backdrop blur: `4px`
- Background: `transparent` → `white/5` on hover
- Border: `white/10` → `white/20` on hover
- Shadow: `0 2px 10px -1px rgba(0,0,0,0.3), 0 0 5px 1px rgba(0,255,255,0.03)`

## Button Styles

### Primary Button (Default)
- Background: `bg-primary/90` = `hsl(180 100% 35% / 0.9)`
- Hover: `hsl(180 100% 30%)`
- Text: White
- Shadow: Large
- Border: None

### Outline Button
- Uses `glass-button` class
- Border: `white/10`
- Background: Transparent with backdrop blur
- Hover: `white/5` background, `white/20` border

### Secondary Button
- Uses `glass-button` class
- Border: None
- Background: Transparent with backdrop blur
- Hover: `white/5` background

### Ghost Button
- Background: Transparent
- Hover: `accent` background

### Button Sizes
- **Default**: `h-10 px-4 py-2`
- **Small**: `h-9 px-3`
- **Large**: `h-11 px-8`
- **Icon**: `h-10 w-10`

## Card Components

### Standard Card
- Border radius: `rounded-lg`
- Border: `border`
- Background: `bg-card`
- Text: `text-card-foreground`
- Shadow: `shadow-sm`

### Feature Cards (FeaturesSection)
- Class: `glass-card border-white/5 p-6 rounded-xl`
- Hover: `border-primary/30`
- Icon container: `p-3 rounded-full bg-primary/10`
- Animation: `animate-scale-in` with staggered delay

### Pricing Cards
- Class: `glass-card p-6 rounded-xl border-white/10`
- Checkmark color: `text-green-500`
- Button: Outline variant with `glass-button`

## Typography

### Headings
- **H1/H2**: Color = `hsl(var(--primary))` (cyan/teal)
- **H3/H4**: Use gradient via `text-gradient` class
- Line height: `1.2`

### Text Gradient Class
- Background clip: text
- Background image: `var(--gradient-teal-smooth)`
- Background size: `200% 200%`
- Background position: `0 50%`

### Body Text
- Default: `text-foreground`
- Muted: `text-muted-foreground`
- Font features: `"ss01", "ss02", "cv01", "cv02", "cv03"`
- Antialiasing: enabled

## Animations

### Keyframes
1. **fade-in**: `0%: opacity 0, translateY(10px)` → `100%: opacity 1, translateY(0)` (0.4s)
2. **fade-in-right**: `0%: opacity 0, translateX(10px)` → `100%: opacity 1, translateX(0)` (0.3s)
3. **scale-in**: `0%: scale(0.97), opacity 0` → `100%: scale(1), opacity 1` (0.2s)
4. **pulse-subtle**: `0%/100%: opacity 1` → `50%: opacity 0.85` (3s infinite)
5. **accordion-down/up**: Radix accordion animations (0.2s)

## Background Effects

### Body Background
**Dark Mode:**
```css
radial-gradient(
  circle at bottom center,
  hsl(180 100% 50% / 0.15) 0%,
  hsl(224 71% 4% / 0) 70%
)
```

**Light Mode:**
```css
radial-gradient(
  circle at bottom center,
  hsl(180 100% 35% / 0.08) 0%,
  hsl(0 0% 100% / 0) 70%
)
```
- Background attachment: `fixed`

### Section Gradients
Hero section: `bg-gradient-to-br from-primary/10 via-transparent to-primary/5`

## Badge Styles
- Border radius: `rounded-full`
- Padding: `px-2.5 py-0.5`
- Font: `text-xs font-semibold`
- **Default**: `bg-primary text-primary-foreground`
- **Secondary**: `bg-secondary text-secondary-foreground`
- **Destructive**: `bg-destructive text-destructive-foreground`
- **Outline**: `text-foreground` with border

## Navigation (PublicHeader)
- Class: `glass-nav border-b border-white/5 py-3 px-6 md:px-8 sticky top-0 z-10`
- Logo height: `h-12 lg:h-14`
- Link color: `text-muted-foreground hover:text-foreground`
- Dropdown: `glass-card border-white/10 p-2 rounded-xl`
- Mobile menu: Full-width dropdown with `glass-nav`

## Footer
- Border: `border-t border-white/5`
- Padding: `py-8 px-6 md:px-8`
- Grid: 5 columns on desktop
- Link color: `text-muted-foreground hover:text-foreground`
- Social icons: `h-4 w-4`

## Icon Colors
- Primary icons: `text-primary`
- Success/Check: `text-green-500`
- Icon containers: `bg-primary/10` with padding

## Spacing
- Container: `mx-auto px-4`
- Section padding: `py-20` (vertical)
- Card padding: `p-6` standard, `p-8` for larger cards
- Grid gaps: `gap-6` standard, `gap-8` for larger layouts

## Transitions
- Default: `transition-colors` or `transition-all duration-200`
- Cubic bezier: `cubic-bezier(0.25, 0.8, 0.25, 1)` for glass effects
- Hover transforms: `group-hover:translate-x-1` for arrows

## Selection
- Background: `primary/20`
- Text: `foreground`

## Scroll Behavior
- HTML: `scroll-smooth`
- Scrollbar hide utility available: `.scrollbar-hide`
