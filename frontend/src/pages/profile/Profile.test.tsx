import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import Profile from './Profile';
const mocks=vi.hoisted(()=>({farmer:vi.fn(),buyer:vi.fn()}));
vi.mock('../../context/AuthContext',()=>({useAuth:()=>({user:{role:'admin',email:'admin@example.test'},refreshUser:vi.fn()})}));
vi.mock('../../services/authService',()=>({authService:{getFarmerProfile:mocks.farmer,getBuyerProfile:mocks.buyer}}));
vi.mock('./AccountSecurity',()=>({default:()=> <section>Account security controls</section>}));
describe('Admin account settings',()=>{
  it('shows account security without calling farmer or buyer profile endpoints',async()=>{
    render(<Profile/>);
    expect(await screen.findByRole('heading',{name:'Account settings'})).toBeInTheDocument();
    expect(screen.getByText('Account security controls')).toBeInTheDocument();
    expect(mocks.farmer).not.toHaveBeenCalled();
    expect(mocks.buyer).not.toHaveBeenCalled();
  });
});
