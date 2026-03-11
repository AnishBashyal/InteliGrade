import { createTheme } from '@mui/material/styles';

// Custom theme for the Intelligent Grading Assistant
export const theme = createTheme({
  palette: {
    primary: {
      main: '#673ab7',      // Deep Purple
      light: '#9c27b0',     // Purple
      dark: '#4527a0',      // Dark Purple
      contrastText: '#ffffff',
    },
    secondary: {
      main: '#9c27b0',      // Purple
      light: '#ba68c8',     // Light Purple
      dark: '#7b1fa2',      // Dark Purple
      contrastText: '#ffffff',
    },
    error: {
      main: '#f44336',
      light: '#e57373',
      dark: '#d32f2f',
    },
    warning: {
      main: '#ff9800',        // Orange (contrasts well with purple)
      light: '#ffb74d',
      dark: '#f57c00',
    },
    info: {
      main: '#e91e63',         // Pink-Magenta (complements purple)
      light: '#f06292',
      dark: '#ad1457',
    },
    success: {
      main: '#4caf50',         // Green (good contrast)
      light: '#81c784',
      dark: '#388e3c',
    },
    background: {
      default: '#fafafa',      // Very light purple-tinted white
      paper: '#ffffff',
    },
    text: {
      primary: '#2e2e2e',      // Dark purple-gray
      secondary: '#6a6a6a',     // Medium purple-gray
    },
    // Custom purple theme colors
    purple: {
      50: '#f3e5f5',
      100: '#e1bee7',
      200: '#ce93d8',
      300: '#ba68c8',
      400: '#ab47bc',
      500: '#9c27b0',
      600: '#8e24aa',
      700: '#7b1fa2',
      800: '#6a1b9a',
      900: '#4a148c',
    },
    // Sophisticated gradient colors
    accent: {
      main: '#8e24aa',          // Rich purple accent
      light: '#e1bee7',         // Very light purple
      dark: '#4a148c',          // Deep purple
      contrast: '#ffffff',
    },
  },
  typography: {
    fontFamily: '"Roboto", "Helvetica", "Arial", sans-serif',
    h1: {
      fontWeight: 600,
      fontSize: '2.5rem',
      lineHeight: 1.2,
    },
    h2: {
      fontWeight: 600,
      fontSize: '2rem',
      lineHeight: 1.3,
    },
    h3: {
      fontWeight: 600,
      fontSize: '1.75rem',
      lineHeight: 1.3,
    },
    h4: {
      fontWeight: 600,
      fontSize: '1.5rem',
      lineHeight: 1.4,
    },
    h5: {
      fontWeight: 600,
      fontSize: '1.25rem',
      lineHeight: 1.4,
    },
    h6: {
      fontWeight: 600,
      fontSize: '1rem',
      lineHeight: 1.4,
    },
    body1: {
      fontSize: '1rem',
      lineHeight: 1.5,
    },
    body2: {
      fontSize: '0.875rem',
      lineHeight: 1.43,
    },
    button: {
      fontWeight: 500,
      textTransform: 'none',
    },
  },
  shape: {
    borderRadius: 8,
  },
  spacing: 8,
  components: {
    MuiButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          padding: '8px 16px',
          fontWeight: 500,
        },
        contained: {
          boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
          '&:hover': {
            boxShadow: '0 4px 8px rgba(0,0,0,0.15)',
          },
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: 12,
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
          '&:hover': {
            boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
          },
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: {
          borderRadius: 12,
        },
      },
    },
    MuiAlert: {
      styleOverrides: {
        root: {
          borderRadius: 12,
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: {
          borderRadius: 16,
        },
      },
    },
    MuiTextField: {
      styleOverrides: {
        root: {
          '& .MuiOutlinedInput-root': {
            borderRadius: 8,
          },
        },
      },
    },
    MuiDialog: {
      styleOverrides: {
        paper: {
          borderRadius: 16,
        },
      },
    },
        MuiAppBar: {
          styleOverrides: {
            root: {
              background: 'linear-gradient(135deg, #673ab7 0%, #9c27b0 100%)',
              boxShadow: '0 4px 20px rgba(103, 58, 183, 0.3)',
            },
          },
        },            
        MuiDrawer: {
          styleOverrides: {
            paper: {
              background: 'linear-gradient(180deg, #ffffff 0%, #faf3ff 100%)',
              borderRight: '2px solid #e1bee7',
            },
          },
        },
        MuiListItem: {
          styleOverrides: {
            root: {
              borderRadius: 8,
              margin: '4px 8px',
              '&:hover': {
                backgroundColor: 'rgba(156, 39, 176, 0.08)',
                transform: 'translateX(4px)',
                transition: 'all 0.2s ease-in-out',
              },
              '&.Mui-selected': {
                backgroundColor: 'rgba(156, 39, 176, 0.12)',
                borderLeft: '4px solid #9c27b0',
                '&:hover': {
                  backgroundColor: 'rgba(156, 39, 176, 0.16)',
                },
              },
            },
          },
        },
    MuiTableCell: {
      styleOverrides: {
        head: {
          fontWeight: 600,
          backgroundColor: 'rgba(0,0,0,0.04)',
        },
      },
    },
    MuiLinearProgress: {
      styleOverrides: {
        root: {
          borderRadius: 4,
        },
      },
    },
  },
  breakpoints: {
    values: {
      xs: 0,
      sm: 600,
      md: 768,
      lg: 1200,
      xl: 1536,
    },
  },
});

export default theme;
