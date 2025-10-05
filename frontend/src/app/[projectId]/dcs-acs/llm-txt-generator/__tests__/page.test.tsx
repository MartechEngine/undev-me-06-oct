import React from 'react';
import { renderWithProviders, screen, fireEvent, waitFor } from '@/test/test-utils';
import { act } from '@testing-library/react';
import LLMTxtGenerator from '../page';

jest.mock('@/lib/useRouteParams', () => ({
  useRouteParams: jest.fn(),
}));

jest.mock('@/hooks/useProjects', () => ({
  usePrimaryDomain: jest.fn(),
}));

jest.mock('@/hooks/useApi', () => ({
  useGenerateLlmTxt: jest.fn(),
}));

jest.mock('@/lib/api', () => ({
  api: {
    dcs: {
      listLlmTxtDrafts: jest.fn(),
      saveLlmTxtDraft: jest.fn(),
      deleteLlmTxtDraft: jest.fn(),
    },
  },
}));

jest.mock('sonner', () => ({
  toast: {
    success: jest.fn(),
    error: jest.fn(),
  },
}));

const { useRouteParams } = jest.requireMock('@/lib/useRouteParams');
const { usePrimaryDomain } = jest.requireMock('@/hooks/useProjects');
const { useGenerateLlmTxt } = jest.requireMock('@/hooks/useApi');
const { api } = jest.requireMock('@/lib/api');
const { toast } = jest.requireMock('sonner');

describe('LLM.txt Generator page', () => {
  let appendChildSpy: jest.SpyInstance;
  let removeChildSpy: jest.SpyInstance;
  let createObjectURLMock: jest.Mock;
  let revokeObjectURLMock: jest.Mock;

  beforeEach(() => {
    jest.clearAllMocks();

    appendChildSpy = jest.spyOn(document.body, 'appendChild');
    removeChildSpy = jest.spyOn(document.body, 'removeChild');
    createObjectURLMock = jest.fn().mockReturnValue('blob:mock-url');
    revokeObjectURLMock = jest.fn();
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (URL as any).createObjectURL = createObjectURLMock;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (URL as any).revokeObjectURL = revokeObjectURLMock;
    jest.spyOn(document, 'createElement').mockImplementation((tag) => document.createElementNS('http://www.w3.org/1999/xhtml', tag));
    window.open = jest.fn();

    (useRouteParams as jest.Mock).mockReturnValue({ projectId: '101' });
    (usePrimaryDomain as jest.Mock).mockReturnValue('example.com');
    (useGenerateLlmTxt as jest.Mock).mockImplementation(() => ({
      mutateAsync: jest.fn().mockResolvedValue({
        data: {
          project_id: 101,
          domain: 'example.com',
          content: 'User-Agent: GPTBot\nAllow: /',
          provider: 'local-llm',
          updated_at: new Date().toISOString(),
        },
      }),
      isPending: false,
    }));
    api.dcs.listLlmTxtDrafts.mockResolvedValue({ data: { drafts: [] } });
    api.dcs.saveLlmTxtDraft.mockResolvedValue({
      data: {
        draft_id: 'draft-1',
        domain: 'example.com',
        provider: 'local-llm',
        updated_at: new Date().toISOString(),
        content: 'User-Agent: GPTBot\nAllow: /',
      },
    });
    api.dcs.deleteLlmTxtDraft.mockResolvedValue({ data: { deleted: true } });
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders generate button and default content', () => {
    renderWithProviders(<LLMTxtGenerator />);
    expect(screen.getByRole('button', { name: /generate llm\.txt/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/Domain override/i)).toHaveValue('example.com');
  });

  it('loads drafts from backend and populates history', async () => {
    api.dcs.listLlmTxtDrafts.mockResolvedValueOnce({
      data: {
        drafts: [{
          draft_id: 'draft-2',
          domain: 'example.com',
          provider: 'vertex-ai',
          updated_at: new Date().toISOString(),
          content: 'User-Agent: ClaudeBot',
        }],
      },
    });

    renderWithProviders(<LLMTxtGenerator />);

    await screen.findByText(/saved drafts/i);
    expect(screen.getByText(/Provider: vertex-ai/i)).toBeInTheDocument();
  });

  it('generates llm.txt and saves history entry', async () => {
    const mutateAsyncSpy = jest.fn().mockResolvedValue({
      data: {
        project_id: 101,
        domain: 'example.com',
        content: 'User-Agent: GPTBot\nAllow: /',
        provider: 'local-llm',
        updated_at: new Date().toISOString(),
      },
    });
    (useGenerateLlmTxt as jest.Mock).mockImplementationOnce(() => ({ mutateAsync: mutateAsyncSpy, isPending: false }));

    renderWithProviders(<LLMTxtGenerator />);

    await waitFor(() => expect(screen.getByLabelText(/Domain override/i)).toHaveValue('example.com'));
    const generateBtn = screen.getByRole('button', { name: /generate llm\.txt/i });
    await act(async () => fireEvent.click(generateBtn));

    await waitFor(() => expect(api.dcs.saveLlmTxtDraft).toHaveBeenCalled());
    expect(toast.success).toHaveBeenCalledWith(expect.stringMatching(/generated successfully/i));
  });

  it('downloads current content when download button clicked', () => {
    renderWithProviders(<LLMTxtGenerator />);
    const [downloadBtn] = screen.getAllByRole('button', { name: /^download$/i });
    fireEvent.click(downloadBtn);

    expect(createObjectURLMock).toHaveBeenCalled();
    expect(appendChildSpy).toHaveBeenCalled();
    expect(removeChildSpy).toHaveBeenCalled();
    expect(revokeObjectURLMock).toHaveBeenCalled();
  });

  it('downloads selected draft content', async () => {
    api.dcs.listLlmTxtDrafts.mockResolvedValueOnce({
      data: {
        drafts: [{
          draft_id: 'draft-1',
          domain: 'example.com',
          provider: 'local-llm',
          updated_at: new Date().toISOString(),
          content: 'User-Agent: GPTBot\nAllow: /',
        }],
      },
    });

    renderWithProviders(<LLMTxtGenerator />);

    const downloadButtons = await screen.findAllByRole('button', { name: /^download$/i });
    fireEvent.click(downloadButtons[downloadButtons.length - 1]);

    expect(createObjectURLMock).toHaveBeenCalled();
    expect(appendChildSpy).toHaveBeenCalled();
    expect(removeChildSpy).toHaveBeenCalled();
    expect(revokeObjectURLMock).toHaveBeenCalled();
  });

  it('loads draft content into editor when history item clicked', async () => {
    api.dcs.listLlmTxtDrafts.mockResolvedValueOnce({
      data: {
        drafts: [{
          draft_id: 'draft-3',
          domain: 'brand.com',
          provider: 'vertex-ai',
          updated_at: new Date().toISOString(),
          content: 'User-Agent: ClaudeBot',
        }],
      },
    });

    renderWithProviders(<LLMTxtGenerator />);

    await screen.findByText(/brand.com/i);
    const loadButtons = await screen.findAllByRole('button', { name: /^load$/i });
    const loadButton = loadButtons[loadButtons.length - 1];
    await act(async () => fireEvent.click(loadButton));

    await waitFor(() => {
      const textarea = screen.getByPlaceholderText(/enter your llm\.txt content/i) as HTMLTextAreaElement;
      expect(textarea.value).toMatch(/ClaudeBot/i);
    });
    expect(toast.success).toHaveBeenCalledWith(expect.stringMatching(/loaded/i));
  });
});
