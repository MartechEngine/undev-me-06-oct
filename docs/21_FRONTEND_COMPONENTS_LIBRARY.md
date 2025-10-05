# Frontend Components Library

## Overview
This document provides specifications for the reusable UI components used throughout the Martech Engine application, ensuring consistency and maintainability across the frontend.

## Component Categories

### 1. Layout Components

#### AppHeader
**Description**: Global application header with project context and user controls
**Props**:
- `projectName` (string): Current project name
- `creditBalance` (number): Current credit balance
- `userAvatar` (string): User avatar URL
- `onProjectChange` (function): Callback when project changes
- `onThemeToggle` (function): Callback for theme switching

**Features**:
- Project selector combobox
- Global search input
- Credit display with top-up link
- Theme toggle switch
- Notification bell with badge
- User menu dropdown

#### Sidebar
**Description**: Navigation sidebar with collapsible sections
**Props**:
- `items` (array): Navigation items with labels and paths
- `activeItem` (string): Currently active navigation item
- `onNavigate` (function): Callback when navigation occurs

**Features**:
- Collapsible sections
- Active state highlighting
- Badge indicators for updates
- Responsive behavior

#### DashboardLayout
**Description**: Grid-based dashboard layout system
**Props**:
- `widgets` (array): Widget components to display
- `onLayoutChange` (function): Callback for layout modifications
- `editable` (boolean): Whether layout is editable

**Features**:
- Responsive grid system
- Drag-and-drop widget repositioning
- Widget resizing
- Layout persistence

### 2. Data Display Components

#### DataCard
**Description**: Standardized card for displaying key metrics
**Props**:
- `title` (string): Card title
- `value` (string|number): Primary value
- `trend` (object): Trend indicator {value, direction}
- `description` (string): Additional context
- `actions` (array): Action buttons

**Features**:
- Trend visualization
- Loading states
- Action button integration
- Clickable for detailed view

#### DataTable
**Description**: Feature-rich data table component
**Props**:
- `columns` (array): Column definitions
- `data` (array): Data rows
- `sortable` (boolean): Enable column sorting
- `filterable` (boolean): Enable column filtering
- `pagination` (boolean): Enable pagination

**Features**:
- Column sorting
- Column filtering
- Pagination controls
- Row selection
- Export functionality
- Responsive design

#### MetricChart
**Description**: Interactive chart component for data visualization
**Props**:
- `type` (string): Chart type (line, bar, pie, etc.)
- `data` (array): Chart data points
- `options` (object): Chart configuration
- `onSelect` (function): Callback for data point selection

**Features**:
- Multiple chart types
- Interactive tooltips
- Zoom and pan capabilities
- Data point selection
- Export to image

### 3. Form Components

#### SmartInput
**Description**: Enhanced input field with validation and suggestions
**Props**:
- `label` (string): Input label
- `value` (string): Current value
- `onChange` (function): Value change callback
- `validator` (function): Validation function
- `suggestions` (array): Auto-complete suggestions

**Features**:
- Real-time validation
- Auto-complete suggestions
- Error messaging
- Character counting
- Password strength indicator

#### CreditInput
**Description**: Specialized input for credit-based operations
**Props**:
- `label` (string): Input label
- `value` (number): Credit value
- `balance` (number): Available credit balance
- `onChange` (function): Value change callback
- `onEstimate` (function): Estimate callback

**Features**:
- Balance display
- Credit estimation
- Validation against balance
- Real-time cost calculation

#### DateRangeSelector
**Description**: Component for selecting date ranges
**Props**:
- `value` (object): Selected date range {start, end}
- `onChange` (function): Range change callback
- `presets` (array): Preset ranges

**Features**:
- Calendar picker
- Preset ranges
- Relative date selection
- Timezone awareness

### 4. Action Components

#### PrimaryButton
**Description**: Prominent action button for primary actions
**Props**:
- `label` (string): Button text
- `onClick` (function): Click callback
- `loading` (boolean): Loading state
- `disabled` (boolean): Disabled state

**Features**:
- Loading spinner
- Disabled state styling
- Icon support
- Multiple size variants

#### QuickAction
**Description**: Contextual quick action button
**Props**:
- `label` (string): Action text
- `icon` (string): Icon identifier
- `onClick` (function): Click callback
- `creditCost` (number): Credit cost if applicable

**Features**:
- Credit cost display
- Icon integration
- Disabled when insufficient credits
- Tooltip with description

#### DataChip
**Description**: Compact data display chip with TTL information
**Props**:
- `label` (string): Chip text
- `ttl` (number): Time-to-live in minutes
- `onRefresh` (function): Refresh callback
- `stale` (boolean): Whether data is stale

**Features**:
- TTL visualization
- Refresh action
- Stale data indication
- Clickable for details

### 5. AI Components

#### AIChatPanel
**Description**: Floating AI assistant chat interface
**Props**:
- `isOpen` (boolean): Whether panel is open
- `onToggle` (function): Toggle callback
- `onSubmit` (function): Message submit callback
- `messages` (array): Chat message history

**Features**:
- Slide-in animation
- Message history
- Typing indicators
- File attachment support
- Context preservation

#### AIPromptInput
**Description**: Specialized input for AI prompts
**Props**:
- `value` (string): Current prompt
- `onChange` (function): Value change callback
- `onSubmit` (function): Submit callback
- `suggestions` (array): Prompt suggestions

**Features**:
- Prompt suggestions
- Multi-line input
- Character limit
- Syntax highlighting

#### EvidenceDrawer
**Description**: Global evidence drawer for citations and sources
**Props**:
- `isOpen` (boolean): Whether drawer is open
- `onClose` (function): Close callback
- `items` (array): Evidence items
- `onExport` (function): Export callback

**Features**:
- Slide-out animation
- Evidence categorization
- Source verification
- Export functionality
- Search and filter

### 6. Utility Components

#### CreditBalance
**Description**: Standardized credit balance display
**Props**:
- `balance` (number): Current balance
- `onTopUp` (function): Top-up callback
- `showHistory` (boolean): Show transaction history

**Features**:
- Formatted display
- Top-up action
- Mini ledger
- Low balance warning

#### NotificationBadge
**Description**: Badge for displaying notification counts
**Props**:
- `count` (number): Notification count
- `max` (number): Maximum display count
- `variant` (string): Badge style variant

**Features**:
- Count overflow handling
- Multiple style variants
- Animation on update
- Click handling

#### ThemeProvider
**Description**: Context provider for theme management
**Props**:
- `theme` (string): Current theme
- `onChange` (function): Theme change callback

**Features**:
- Light/dark/system modes
- CSS variable injection
- Local storage persistence
- System preference detection

## Design System

### Colors
- **Primary**: #007bff (blue)
- **Secondary**: #6c757d (gray)
- **Success**: #28a745 (green)
- **Warning**: #ffc107 (yellow)
- **Danger**: #dc3545 (red)
- **Light**: #f8f9fa (light gray)
- **Dark**: #343a40 (dark gray)

### Typography
- **Font Family**: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto
- **Font Sizes**: 
  - Small: 12px
  - Base: 14px
  - Large: 16px
  - XL: 18px
  - XXL: 24px
- **Font Weights**: 
  - Regular: 400
  - Medium: 500
  - Bold: 600

### Spacing
- **Scale**: 4px base unit
- **Tokens**: 
  - xs: 4px
  - sm: 8px
  - md: 16px
  - lg: 24px
  - xl: 32px
  - xxl: 48px

## Component Integration Patterns

### 1. Data Flow
- Components receive data via props
- State changes communicated via callbacks
- Global state managed via Zustand
- Real-time updates via SSE

### 2. Error Handling
- Error boundaries for component groups
- User-friendly error messages
- Retry mechanisms
- Graceful degradation

### 3. Performance
- Memoization for expensive calculations
- Virtual scrolling for large lists
- Lazy loading for non-critical components
- Bundle splitting by route

## Testing Guidelines

### 1. Unit Tests
- Test component rendering with different props
- Verify event handling
- Check state management
- Validate accessibility

### 2. Integration Tests
- Test component interaction
- Verify data flow
- Check API integration
- Validate error scenarios

### 3. Visual Regression
- Snapshot testing
- Cross-browser compatibility
- Responsive behavior
- Theme switching

## Accessibility Standards

### 1. WCAG Compliance
- Level AA compliance
- Proper semantic HTML
- Keyboard navigation
- Screen reader support

### 2. ARIA Implementation
- Proper ARIA roles
- Live regions for updates
- Label associations
- Focus management
