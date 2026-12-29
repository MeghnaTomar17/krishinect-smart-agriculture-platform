import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const mocks = vi.hoisted(() => ({
  auth: vi.fn(),
  getThreads: vi.fn(),
  getConversationPage: vi.fn(),
  sendMessage: vi.fn(),
  getListing: vi.fn(),
}));
vi.mock('../../context/AuthContext', () => ({ useAuth: mocks.auth }));
vi.mock('../../services/messageService', () => ({
  messageService: {
    getThreads: mocks.getThreads,
    getConversationPage: mocks.getConversationPage,
    sendMessage: mocks.sendMessage,
  },
}));
vi.mock('../../services/cropService', () => ({ cropService: { getListing: mocks.getListing } }));
vi.mock('../../services/api', () => ({ getErrorMessage: () => 'Message service unavailable' }));

import Chat from './Chat';

const thread = {
  other_user_id: 'farmer-1',
  other_user_name: 'Farmer One',
  last_message: 'Hello buyer',
  last_message_at: '2026-12-13T00:00:00Z',
  unread_count: 0,
  listing_id: null,
  listing_title: null,
};
const message = {
  id: 'message-1', sender_id: 'farmer-1', recipient_id: 'buyer-1', listing_id: null,
  body: 'Hello buyer', status: 'sent' as const, created_at: '2026-12-13T00:00:00Z',
  sender_name: 'Farmer One', recipient_name: 'Buyer One',
};
const page = { messages: [message], hasMore: false, nextCursor: null };

describe('Chat page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.auth.mockReturnValue({ user: { id: 'buyer-1', role: 'buyer' } });
    mocks.getThreads.mockResolvedValue([thread]);
    mocks.getConversationPage.mockResolvedValue(page);
    mocks.sendMessage.mockResolvedValue({ ...message, id: 'message-2', body: 'Is it available?' });
  });

  it('loads the selected conversation and sends a message to that participant', async () => {
    render(<MemoryRouter initialEntries={['/messages?with=farmer-1']}><Chat /></MemoryRouter>);
    expect(await screen.findByRole('heading', { name: 'Farmer One' })).toBeInTheDocument();
    const input = screen.getByPlaceholderText('Write a message...');
    const user = userEvent.setup();
    await user.type(input, 'Is it available?');
    await user.click(screen.getByRole('button', { name: 'Send message' }));
    await waitFor(() => expect(mocks.sendMessage).toHaveBeenCalledOnce());
    expect(mocks.sendMessage).toHaveBeenCalledWith({
      body: 'Is it available?', recipient_id: 'farmer-1', listing_id: undefined,
    });
  });

  it('shows an empty inbox and retries a thread-list failure', async () => {
    mocks.getThreads.mockRejectedValueOnce(new Error('network failure')).mockResolvedValueOnce([]);
    render(<MemoryRouter><Chat /></MemoryRouter>);
    expect(await screen.findByRole('alert')).toHaveTextContent('Message service unavailable');
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('No conversations yet.')).toBeInTheDocument();
    expect(mocks.getThreads).toHaveBeenCalledTimes(2);
  });

  it('never renders a slower previous conversation under the newly selected participant', async () => {
    const second = { ...thread, other_user_id: 'farmer-2', other_user_name: 'Farmer Two', last_message: 'Second preview' };
    mocks.getThreads.mockResolvedValue([thread, second]);
    let resolveFirst!: (value: typeof page) => void;
    const first = new Promise<typeof page>(resolve => { resolveFirst = resolve; });
    mocks.getConversationPage.mockImplementation((id: string) => id === 'farmer-1' ? first : Promise.resolve({ ...page, messages: [{ ...message, id: 'second', sender_id: 'farmer-2', body: 'Second conversation' }] }));
    render(<MemoryRouter initialEntries={['/messages?with=farmer-1']}><Chat /></MemoryRouter>);
    await waitFor(() => expect(mocks.getConversationPage).toHaveBeenCalledWith('farmer-1'));
    await userEvent.setup().click(screen.getByRole('button', { name: /Farmer Two/ }));
    expect(await screen.findByText('Second conversation')).toBeInTheDocument();
    await act(async () => { resolveFirst(page); await first; });
    const panel = screen.getByRole('heading', { name: 'Farmer Two' }).closest('section')!;
    expect(within(panel).queryByText('Hello buyer')).not.toBeInTheDocument();
    expect(within(panel).getByText('Second conversation')).toBeInTheDocument();
  });
});
