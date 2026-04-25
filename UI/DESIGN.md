---
name: Objective Authority
colors:
  surface: '#f7f9fb'
  surface-dim: '#d8dadc'
  surface-bright: '#f7f9fb'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f2f4f6'
  surface-container: '#eceef0'
  surface-container-high: '#e6e8ea'
  surface-container-highest: '#e0e3e5'
  on-surface: '#191c1e'
  on-surface-variant: '#45464d'
  inverse-surface: '#2d3133'
  inverse-on-surface: '#eff1f3'
  outline: '#76777d'
  outline-variant: '#c6c6cd'
  surface-tint: '#565e74'
  primary: '#000000'
  on-primary: '#ffffff'
  primary-container: '#131b2e'
  on-primary-container: '#7c839b'
  inverse-primary: '#bec6e0'
  secondary: '#515f74'
  on-secondary: '#ffffff'
  secondary-container: '#d5e3fc'
  on-secondary-container: '#57657a'
  tertiary: '#000000'
  on-tertiary: '#ffffff'
  tertiary-container: '#161c22'
  on-tertiary-container: '#7e848c'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#dae2fd'
  primary-fixed-dim: '#bec6e0'
  on-primary-fixed: '#131b2e'
  on-primary-fixed-variant: '#3f465c'
  secondary-fixed: '#d5e3fc'
  secondary-fixed-dim: '#b9c7df'
  on-secondary-fixed: '#0d1c2e'
  on-secondary-fixed-variant: '#3a485b'
  tertiary-fixed: '#dde3eb'
  tertiary-fixed-dim: '#c1c7cf'
  on-tertiary-fixed: '#161c22'
  on-tertiary-fixed-variant: '#41474e'
  background: '#f7f9fb'
  on-background: '#191c1e'
  surface-variant: '#e0e3e5'
typography:
  h1:
    fontFamily: newsreader
    fontSize: 48px
    fontWeight: '600'
    lineHeight: '1.1'
  h2:
    fontFamily: newsreader
    fontSize: 32px
    fontWeight: '600'
    lineHeight: '1.2'
  h3:
    fontFamily: newsreader
    fontSize: 24px
    fontWeight: '500'
    lineHeight: '1.3'
  h4:
    fontFamily: newsreader
    fontSize: 20px
    fontWeight: '500'
    lineHeight: '1.4'
  body-lg:
    fontFamily: publicSans
    fontSize: 18px
    fontWeight: '400'
    lineHeight: '1.7'
  body-md:
    fontFamily: publicSans
    fontSize: 16px
    fontWeight: '400'
    lineHeight: '1.6'
  label-sm:
    fontFamily: publicSans
    fontSize: 12px
    fontWeight: '600'
    lineHeight: '1.2'
    letterSpacing: 0.05em
  metadata:
    fontFamily: publicSans
    fontSize: 13px
    fontWeight: '400'
    lineHeight: '1.4'
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  unit: 8px
  container-max: 1280px
  gutter: 24px
  margin-edge: 32px
  section-gap: 64px
---

## Brand & Style

The brand personality for this design system is intellectual, impartial, and archival. It is designed to evoke the feeling of a digital broadsheet—an interface that prioritizes information density without sacrificing clarity or breathability. The target audience is the informed professional who requires a high-signal, low-noise environment for news consumption.

The design style follows a refined **Minimalism** approach. It leans heavily on typographic hierarchy and generous white space to create a "sanctuary for reading." By stripping away unnecessary ornamentation and flashy transitions, the system centers the user’s attention on the integrity of the reporting. Visual interest is generated through precise alignment and the rhythmic repetition of structured data components.

## Colors

The color palette is anchored in deep, trustworthy neutrals. The primary Navy (#0F172A) provides a rock-solid foundation for text and navigational elements, ensuring maximum contrast and legibility. Secondary Slate tones are used for metadata and secondary UI elements to reduce visual weight.

Accent colors are strictly functional, used solely to categorize content and provide quick visual orientation. These accents should be applied sparingly—as a 2px top-border on cards, a small bullet, or a subtle tag background—to prevent the UI from feeling overly colorful or biased. The background uses a slightly off-white "Paper" tint (#F8FAFC) to reduce eye strain during long-form reading.

## Typography

This design system utilizes a high-contrast typographic pairing to distinguish between editorial narrative and functional interface.

**Newsreader** is the authoritative voice of the platform, used for all headlines and pull quotes. Its literary qualities suggest a history of quality journalism. Large headlines should use a tighter line height to maintain a cohesive visual block.

**Public Sans** is the utilitarian workhorse, used for body text, metadata, and all UI controls. It was chosen for its institutional clarity and neutral tone. Long-form body text is set at a comfortable 18px with an airy 1.7 line height to facilitate deep focus and prevent line-skipping. Labels and metadata utilize uppercase styles with slight tracking (letter-spacing) to create a distinct visual "mode" for administrative information.

## Layout & Spacing

This design system employs a **Fixed Grid** model for desktop viewports, centered at a maximum width of 1280px. This constraint ensures that line lengths for articles remain within the optimal 65–75 character range for readability.

The layout is built on a 12-column grid with a 24px gutter. Vertical rhythm is governed by a strict 8px base unit. 
- **Section Gaps (64px):** Used to separate major content clusters (e.g., Top Stories vs. Opinion).
- **Component Padding:** Standardized at 16px or 24px to ensure touch targets are sufficient and content does not feel cramped.
- **The "Perspectives" Split:** A unique layout feature where columns 1-6 and 7-12 are used to display contrasting viewpoints side-by-side, maintaining identical vertical alignment to allow for direct comparison.

## Elevation & Depth

To maintain a clean and objective aesthetic, this design system avoids heavy shadows and traditional skeuomorphism. Depth is conveyed through **Low-Contrast Outlines** and **Tonal Layers**.

- **Surface Levels:** The main background is the lowest level. Subtle cards and content containers use a pure white background with a 1px border (#E2E8F0) to lift them slightly.
- **Interactivity:** Elements like active buttons or focused input fields use a slightly darker border or a very soft, diffused ambient shadow (0px 4px 12px rgba(15, 23, 42, 0.05)) to indicate state without breaking the flat, editorial feel.
- **Scrims:** When modals are necessary, a high-transparency Navy overlay is used to dim the background, keeping the focus strictly on the presented information.

## Shapes

The shape language is conservative and professional. The system uses a **Soft (1)** roundedness level (0.25rem/4px) for most components. This subtle rounding removes the harshness of sharp corners—making the UI feel modern—while retaining the structural discipline expected from an authoritative source.

- **Buttons & Chips:** Use the standard 4px radius.
- **Cards:** Utilize the 4px radius with 1px strokes.
- **Data Viz Bars:** Should have square ends or very minimal rounding (2px) to maintain the precision of the data being represented.

## Components

### News Cards
Cards are the primary content vehicle. They feature a 1px border (#E2E8F0) and no shadow. The headline (Newsreader) is always the most prominent element, followed by a brief lead-in and metadata (author, timestamp, category).

### Perspective Comparison
A specialized component consisting of two symmetrical containers placed side-by-side. Each side features a "bias indicator" (a small horizontal scale) at the top to transparently label the source's lean, followed by the headline and a summarized bulleted list of key arguments.

### Data Visualization (Bias & Trending)
- **Bias Spread:** A horizontal track with a neutral center point. A small Navy diamond indicates the position of the article on the spectrum.
- **Trending Score:** A minimalist line sparkline (no fill) paired with a bold number, showing the velocity of the story's traction over 24 hours.

### Buttons & Inputs
Buttons use a solid Navy background for primary actions and a ghost style (border only) for secondary actions. Text is always Public Sans, Semi-Bold, and centered. Input fields are rectangular with 1px borders, using a light slate color for placeholder text to maintain a quiet UI.

### Navigation
A top-level persistent bar with a "sticky" behavior. It uses a pure white background and a subtle bottom border to separate it from the content. Categories are displayed in a simple horizontal list with active states indicated by an underline in the category's specific accent color.