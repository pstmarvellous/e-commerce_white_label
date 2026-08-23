import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminNotificationTemplate } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { Modal } from '../components/Modal';
import { PermissionGuard } from '../auth/PermissionGuard';
import { Bell, Edit } from 'lucide-react';

export const NotificationsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedTemplate, setSelectedTemplate] = useState<AdminNotificationTemplate | null>(null);
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState('');
  const [whatsappTemplate, setWhatsappTemplate] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.notificationTemplates(),
    queryFn: adminApi.listNotificationTemplates,
  });

  const templates: AdminNotificationTemplate[] = data?.templates || [];

  const updateMutation = useMutation({
    mutationFn: ({ id, updates }: { id: string; updates: Partial<AdminNotificationTemplate> }) =>
      adminApi.updateNotificationTemplate(id, updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.notificationTemplates() });
      setSelectedTemplate(null);
    },
  });

  const handleOpenEdit = (t: AdminNotificationTemplate) => {
    setSelectedTemplate(t);
    setSubject(t.title_template || t.subject || '');
    setBody(t.body_template || '');
    setWhatsappTemplate(t.whatsapp_template_name || '');
  };

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTemplate) return;
    updateMutation.mutate({
      id: selectedTemplate.id,
      updates: {
        title_template: subject,
        body_template: body,
        whatsapp_template_name: whatsappTemplate,
        event_type: selectedTemplate.event_type,
        channel: selectedTemplate.channel,
      },
    });
  };

  const columns: Column<AdminNotificationTemplate>[] = [
    {
      header: 'Business Event',
      accessor: (t) => (
        <div className="flex items-center gap-2">
          <div className="p-1.5 rounded bg-indigo-50 text-indigo-600">
            <Bell className="w-3.5 h-3.5" />
          </div>
          <span className="font-mono font-bold text-slate-900">{t.event_type}</span>
        </div>
      ),
    },
    {
      header: 'Channel',
      accessor: (t) => (
        <span
          className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${
            t.channel === 'WHATSAPP'
              ? 'bg-emerald-50 text-emerald-700'
              : t.channel === 'EMAIL'
              ? 'bg-blue-50 text-blue-700'
              : 'bg-purple-50 text-purple-700'
          }`}
        >
          {t.channel}
        </span>
      ),
    },
    {
      header: 'Subject / Template',
      accessor: (t) => <span className="text-sm text-slate-700">{t.subject || t.whatsapp_template_name || '-'}</span>,
    },
    {
      header: 'Actions',
      accessor: (t) => (
        <PermissionGuard permission="settings.manage">
          <button
            onClick={() => handleOpenEdit(t)}
            className="inline-flex items-center gap-1 px-3 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold transition"
          >
            <Edit className="w-3.5 h-3.5" />
            <span>Edit Template</span>
          </button>
        </PermissionGuard>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-base font-bold text-slate-900">Notification & WhatsApp Templates</h2>
        <p className="text-xs text-slate-500">
          Configure multi-channel templates with dynamic placeholders (e.g. &#123;&#123; order_number &#125;&#125;)
        </p>
      </div>

      <DataTable columns={columns} data={templates} isLoading={isLoading} emptyMessage="No templates configured." />

      {/* Edit Template Modal */}
      {selectedTemplate && (
        <Modal
          isOpen={!!selectedTemplate}
          onClose={() => setSelectedTemplate(null)}
          title={`Edit Template: ${selectedTemplate.event_type} (${selectedTemplate.channel})`}
          size="md"
        >
          <form onSubmit={handleSave} className="space-y-4">
            {selectedTemplate.channel === 'EMAIL' && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Email Subject *
                </label>
                <input
                  type="text"
                  required
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </div>
            )}

            {selectedTemplate.channel === 'WHATSAPP' && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Meta WhatsApp Template Name *
                </label>
                <input
                  type="text"
                  required
                  value={whatsappTemplate}
                  onChange={(e) => setWhatsappTemplate(e.target.value)}
                  placeholder="e.g. order_confirmation_v1"
                  className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm font-mono outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Body Template Content *
              </label>
              <textarea
                required
                rows={5}
                value={body}
                onChange={(e) => setBody(e.target.value)}
                className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm font-mono outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div className="flex justify-end gap-3 pt-3 border-t border-slate-200">
              <button
                type="button"
                onClick={() => setSelectedTemplate(null)}
                className="px-4 py-2 text-sm text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={updateMutation.isPending}
                className="px-4 py-2 text-sm text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg font-medium transition"
              >
                {updateMutation.isPending ? 'Saving...' : 'Save Template'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
