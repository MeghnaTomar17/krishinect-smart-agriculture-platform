import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const notifications = vi.hoisted(() => ({
  listPage: vi.fn(),
  markRead: vi.fn(),
  markAllRead: vi.fn(),
}));
vi.mock('../../services/notificationService', () => ({ notificationService: notifications }));
vi.mock('../../services/api', () => ({ getErrorMessage: () => 'Notification service unavailable' }));

import Notifications from './Notifications';

const item = {
  id: 'notification-1',
  type: 'message.received',
  payload: { message_id: 'message-1', sender_id: 'sender-1', message_available: true },
  is_read: false,
  created_at: '2026-12-13T00:00:00Z',
};

describe('Notifications page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    notifications.listPage.mockResolvedValue({ items: [item], hasMore: true });
    notifications.markAllRead.mockResolvedValue(1);
    notifications.markRead.mockResolvedValue({ ...item, is_read: true });
  });

  it('does not report an empty inbox when loading fails', async () => {
    notifications.listPage.mockRejectedValueOnce(new Error('offline'));
    render(<MemoryRouter><Notifications /></MemoryRouter>);
    expect(await screen.findByRole('alert')).toHaveTextContent('Notification service unavailable');
    expect(screen.queryByText("You're all caught up")).not.toBeInTheDocument();
  });

  it('paginates recipient notifications and marks the visible items read', async () => {
    render(<MemoryRouter><Notifications /></MemoryRouter>);
    expect(await screen.findByText('You received a new message.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open message' })).toHaveAttribute(
      'href', '/messages?with=sender-1&message=message-1',
    );

    await userEvent.setup().click(screen.getByRole('button', { name: 'Mark all as read' }));
    await waitFor(() => expect(notifications.markAllRead).toHaveBeenCalledOnce());
    expect(screen.queryByRole('button', { name: 'Mark all as read' })).not.toBeInTheDocument();

    await userEvent.setup().click(screen.getByRole('button', { name: 'Next' }));
    await waitFor(() => expect(notifications.listPage).toHaveBeenLastCalledWith(20));
  });
});
