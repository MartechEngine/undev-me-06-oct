import { faker } from '@faker-js/faker';
import { v4 as uuidv4 } from 'uuid';

// User and Authentication Types
export interface User {
  id: string;
  email: string;
  name: string;
  avatar?: string;
  role: 'admin' | 'user' | 'viewer';
  createdAt: string;
  lastLogin: string;
}

export interface Project {
  id: string;
  name: string;
  description: string;
  url: string;
  createdAt: string;
  updatedAt: string;
  status: 'active' | 'paused' | 'archived';
  owner: User;
}

// SEO Toolkit Types
export interface KeywordData {
  keyword: string;
  volume: number;
  difficulty: number;
  cpc: number;
  trend: number[];
  serp: SerpResult[];
}

export interface SerpResult {
  position: number;
  title: string;
  url: string;
  description: string;
  domain: string;
}

export interface BacklinkData {
  id: string;
  sourceUrl: string;
  targetUrl: string;
  anchorText: string;
  domainAuthority: number;
  linkType: 'dofollow' | 'nofollow';
  discovered: string;
}

// Content Toolkit Types
export interface ContentIdea {
  id: string;
  title: string;
  description: string;
  keywords: string[];
  difficulty: number;
  estimatedTraffic: number;
  contentType: 'blog' | 'landing' | 'product' | 'guide';
  status: 'idea' | 'in-progress' | 'published';
}

// DCS & ACS Types
export interface AuditIssue {
  id: string;
  type: 'technical' | 'content' | 'performance' | 'accessibility';
  severity: 'critical' | 'high' | 'medium' | 'low';
  title: string;
  description: string;
  url: string;
  impact: number;
  fixComplexity: 'easy' | 'medium' | 'hard';
}

// Reporting Types
export interface AnalyticsData {
  date: string;
  sessions: number;
  pageviews: number;
  bounceRate: number;
  avgSessionDuration: number;
  conversions: number;
}

// Mock Data Generators
export const generateMockUser = (): User => ({
  id: uuidv4(),
  email: faker.internet.email(),
  name: faker.person.fullName(),
  avatar: faker.image.avatar(),
  role: faker.helpers.arrayElement(['admin', 'user', 'viewer']),
  createdAt: faker.date.past().toISOString(),
  lastLogin: faker.date.recent().toISOString(),
});

export const generateMockProject = (): Project => ({
  id: uuidv4(),
  name: faker.company.name(),
  description: faker.lorem.sentence(),
  url: faker.internet.url(),
  createdAt: faker.date.past().toISOString(),
  updatedAt: faker.date.recent().toISOString(),
  status: faker.helpers.arrayElement(['active', 'paused', 'archived']),
  owner: generateMockUser(),
});

export const generateMockKeywordData = (): KeywordData => ({
  keyword: faker.lorem.words(2),
  volume: faker.number.int({ min: 100, max: 50000 }),
  difficulty: faker.number.int({ min: 1, max: 100 }),
  cpc: faker.number.float({ min: 0.1, max: 10, fractionDigits: 2 }),
  trend: Array.from({ length: 12 }, () => faker.number.int({ min: 0, max: 100 })),
  serp: Array.from({ length: 10 }, (_, index) => ({
    position: index + 1,
    title: faker.lorem.sentence(),
    url: faker.internet.url(),
    description: faker.lorem.paragraph(),
    domain: faker.internet.domainName(),
  })),
});

export const generateMockBacklinkData = (): BacklinkData => ({
  id: uuidv4(),
  sourceUrl: faker.internet.url(),
  targetUrl: faker.internet.url(),
  anchorText: faker.lorem.words(3),
  domainAuthority: faker.number.int({ min: 1, max: 100 }),
  linkType: faker.helpers.arrayElement(['dofollow', 'nofollow']),
  discovered: faker.date.recent().toISOString(),
});

export const generateMockContentIdea = (): ContentIdea => ({
  id: uuidv4(),
  title: faker.lorem.sentence(),
  description: faker.lorem.paragraph(),
  keywords: Array.from({ length: 5 }, () => faker.lorem.word()),
  difficulty: faker.number.int({ min: 1, max: 100 }),
  estimatedTraffic: faker.number.int({ min: 100, max: 10000 }),
  contentType: faker.helpers.arrayElement(['blog', 'landing', 'product', 'guide']),
  status: faker.helpers.arrayElement(['idea', 'in-progress', 'published']),
});

export const generateMockAuditIssue = (): AuditIssue => ({
  id: uuidv4(),
  type: faker.helpers.arrayElement(['technical', 'content', 'performance', 'accessibility']),
  severity: faker.helpers.arrayElement(['critical', 'high', 'medium', 'low']),
  title: faker.lorem.sentence(),
  description: faker.lorem.paragraph(),
  url: faker.internet.url(),
  impact: faker.number.int({ min: 1, max: 100 }),
  fixComplexity: faker.helpers.arrayElement(['easy', 'medium', 'hard']),
});

export const generateMockAnalyticsData = (days: number = 30): AnalyticsData[] => {
  return Array.from({ length: days }, (_, index) => ({
    date: faker.date.recent({ days: days - index }).toISOString().split('T')[0],
    sessions: faker.number.int({ min: 100, max: 5000 }),
    pageviews: faker.number.int({ min: 200, max: 15000 }),
    bounceRate: faker.number.float({ min: 0.2, max: 0.8, fractionDigits: 2 }),
    avgSessionDuration: faker.number.int({ min: 60, max: 600 }),
    conversions: faker.number.int({ min: 0, max: 100 }),
  }));
};

// Pre-generated mock data sets
export const mockUsers: User[] = Array.from({ length: 20 }, generateMockUser);
export const mockProjects: Project[] = Array.from({ length: 10 }, generateMockProject);
export const mockKeywords: KeywordData[] = Array.from({ length: 50 }, generateMockKeywordData);
export const mockBacklinks: BacklinkData[] = Array.from({ length: 100 }, generateMockBacklinkData);
export const mockContentIdeas: ContentIdea[] = Array.from({ length: 30 }, generateMockContentIdea);
export const mockAuditIssues: AuditIssue[] = Array.from({ length: 25 }, generateMockAuditIssue);
export const mockAnalytics: AnalyticsData[] = generateMockAnalyticsData(90);

// Default test user for login
export const testUser: User = {
  id: 'test-user-id',
  email: 'test@example.com',
  name: 'Test User',
  avatar: faker.image.avatar(),
  role: 'admin',
  createdAt: '2024-01-01T00:00:00Z',
  lastLogin: new Date().toISOString(),
};

// Default test project
export const testProject: Project = {
  id: 'test-project-id',
  name: 'Test Project',
  description: 'Default test project for development',
  url: 'https://example.com',
  createdAt: '2024-01-01T00:00:00Z',
  updatedAt: new Date().toISOString(),
  status: 'active',
  owner: testUser,
};
