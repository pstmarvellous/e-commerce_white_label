import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminRole, AdminStaffUser } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { Modal } from '../components/Modal';
import { PermissionGuard } from '../auth/PermissionGuard';
import { Shield, UserPlus } from 'lucide-react';

export const StaffPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedUser, setSelectedUser] = useState<AdminStaffUser | null>(null);
  const [selectedRole, setSelectedRole] = useState('MANAGER');

  const { data: staffData, isLoading } = useQuery({
    queryKey: adminKeys.staff(),
    queryFn: adminApi.listStaffUsers,
  });

  const { data: rolesData } = useQuery({
    queryKey: adminKeys.roles(),
    queryFn: adminApi.listRoles,
  });

  const staffUsers: AdminStaffUser[] = (staffData?.users || []).filter((u) => u.is_staff || u.is_superuser);
  const roles: AdminRole[] = rolesData?.roles || [];

  const assignRoleMutation = useMutation({
    mutationFn: ({ userId, roleCode }: { userId: string; roleCode: string }) =>
      adminApi.assignStaffRole(userId, { role_code: roleCode }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.staff() });
      setSelectedUser(null);
    },
  });

  const handleAssignSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedUser) return;
    assignRoleMutation.mutate({
      userId: selectedUser.id,
      roleCode: selectedRole,
    });
  };

  const columns: Column<AdminStaffUser>[] = [
    {
      header: 'Staff Member',
      accessor: (u) => (
        <div>
          <span className="font-bold text-slate-900">
            {u.first_name ? `${u.first_name} ${u.last_name}` : u.email}
          </span>
          <span className="block text-xs text-slate-400">{u.email}</span>
        </div>
      ),
    },
    {
      header: 'Assigned Roles',
      accessor: (u) => (
        <div className="flex flex-wrap gap-1">
          {u.is_superuser && (
            <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-purple-50 text-purple-700">
              SUPER_ADMIN
            </span>
          )}
          {u.roles?.map((r, idx) => (
            <span key={idx} className="px-2 py-0.5 rounded-full text-xs font-semibold bg-indigo-50 text-indigo-700">
              {r}
            </span>
          ))}
        </div>
      ),
    },
    {
      header: 'Actions',
      accessor: (u) => (
        <PermissionGuard permission="staff.manage">
          <button
            onClick={() => setSelectedUser(u)}
            className="inline-flex items-center gap-1 px-3 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold transition"
          >
            <Shield className="w-3.5 h-3.5 text-indigo-600" />
            <span>Assign Role</span>
          </button>
        </PermissionGuard>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-900">Staff Management</h2>
          <p className="text-xs text-slate-500">Manage internal staff members and RBAC role assignments</p>
        </div>
      </div>

      <DataTable columns={columns} data={staffUsers} isLoading={isLoading} emptyMessage="No staff users found." />

      {/* Assign Role Modal */}
      {selectedUser && (
        <Modal
          isOpen={!!selectedUser}
          onClose={() => setSelectedUser(null)}
          title={`Assign Staff Role: ${selectedUser.email}`}
          size="sm"
        >
          <form onSubmit={handleAssignSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Select Role
              </label>
              <select
                value={selectedRole}
                onChange={(e) => setSelectedRole(e.target.value)}
                className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm bg-white outline-none focus:ring-2 focus:ring-indigo-500"
              >
                {roles.map((r) => (
                  <option key={r.id} value={r.code}>
                    {r.name} ({r.code})
                  </option>
                ))}
              </select>
            </div>

            <div className="flex justify-end gap-3 pt-3 border-t border-slate-200">
              <button
                type="button"
                onClick={() => setSelectedUser(null)}
                className="px-4 py-2 text-sm text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={assignRoleMutation.isPending}
                className="px-4 py-2 text-sm text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg font-medium transition"
              >
                {assignRoleMutation.isPending ? 'Assigning...' : 'Confirm Role'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
