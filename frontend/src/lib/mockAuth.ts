import { User, testUser } from './mockData';

// Authentication state management
export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

// Mock authentication service
export class MockAuthService {
  private static instance: MockAuthService;
  private authState: AuthState = {
    user: null,
    isAuthenticated: false,
    isLoading: false,
    error: null,
  };

  private listeners: ((state: AuthState) => void)[] = [];

  static getInstance(): MockAuthService {
    if (!MockAuthService.instance) {
      MockAuthService.instance = new MockAuthService();
    }
    return MockAuthService.instance;
  }

  // Subscribe to auth state changes
  subscribe(listener: (state: AuthState) => void): () => void {
    this.listeners.push(listener);
    return () => {
      const index = this.listeners.indexOf(listener);
      if (index > -1) {
        this.listeners.splice(index, 1);
      }
    };
  }

  // Notify all listeners of state changes
  private notifyListeners(): void {
    this.listeners.forEach(listener => listener(this.authState));
  }

  // Get current auth state
  getAuthState(): AuthState {
    return { ...this.authState };
  }

  // Mock login function
  async login(credentials: LoginCredentials): Promise<{ success: boolean; error?: string }> {
    this.authState.isLoading = true;
    this.authState.error = null;
    this.notifyListeners();

    // Simulate API delay
    await new Promise(resolve => setTimeout(resolve, 1000));

    // Mock authentication logic
    if (credentials.email === 'test@example.com' && credentials.password === 'Test@123') {
      this.authState = {
        user: { ...testUser, lastLogin: new Date().toISOString() },
        isAuthenticated: true,
        isLoading: false,
        error: null,
      };
      
      // Store in localStorage for persistence
      localStorage.setItem('mockAuth', JSON.stringify({
        user: this.authState.user,
        isAuthenticated: true,
      }));

      this.notifyListeners();
      return { success: true };
    } else {
      this.authState = {
        user: null,
        isAuthenticated: false,
        isLoading: false,
        error: 'Invalid email or password',
      };
      this.notifyListeners();
      return { success: false, error: 'Invalid email or password' };
    }
  }

  // Mock logout function
  async logout(): Promise<void> {
    this.authState.isLoading = true;
    this.notifyListeners();

    // Simulate API delay
    await new Promise(resolve => setTimeout(resolve, 500));

    this.authState = {
      user: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,
    };

    // Clear localStorage
    localStorage.removeItem('mockAuth');
    this.notifyListeners();
  }

  // Initialize auth state from localStorage
  initializeAuth(): void {
    try {
      const stored = localStorage.getItem('mockAuth');
      if (stored) {
        const { user, isAuthenticated } = JSON.parse(stored);
        if (isAuthenticated && user) {
          this.authState = {
            user,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          };
          this.notifyListeners();
        }
      }
    } catch (error) {
      console.error('Error initializing auth from localStorage:', error);
      localStorage.removeItem('mockAuth');
    }
  }

  // Mock password reset
  async resetPassword(email: string): Promise<{ success: boolean; error?: string }> {
    this.authState.isLoading = true;
    this.notifyListeners();

    await new Promise(resolve => setTimeout(resolve, 1000));

    this.authState.isLoading = false;
    this.notifyListeners();

    if (email === 'test@example.com') {
      return { success: true };
    } else {
      return { success: false, error: 'Email not found' };
    }
  }

  // Mock user profile update
  async updateProfile(updates: Partial<User>): Promise<{ success: boolean; error?: string }> {
    if (!this.authState.isAuthenticated || !this.authState.user) {
      return { success: false, error: 'Not authenticated' };
    }

    this.authState.isLoading = true;
    this.notifyListeners();

    await new Promise(resolve => setTimeout(resolve, 500));

    this.authState.user = { ...this.authState.user, ...updates };
    this.authState.isLoading = false;

    // Update localStorage
    localStorage.setItem('mockAuth', JSON.stringify({
      user: this.authState.user,
      isAuthenticated: true,
    }));

    this.notifyListeners();
    return { success: true };
  }
}

// Export singleton instance
export const mockAuthService = MockAuthService.getInstance();
