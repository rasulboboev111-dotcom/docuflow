filename = r"c:\projects\docuflow\templates\core\user_list.html"
with open(filename, "r", encoding="utf-8") as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    # If a line contains both opening and closing of a tag, it's fine.
    # If it only contains opening, we need to merge with next.
    new_lines.append(line.strip())

# This is too simple. Let's just do a clean rewrite in python.
template = """{% extends 'base.html' %}
{% block title %}Идоракунии корбарон - DocuFlow{% endblock %}
{% block content %}
<div class="space-y-8">
    <div class="flex items-center justify-between">
        <div>
            <h1 class="text-2xl font-bold text-gray-900 dark:text-white">Идоракунии корбарон</h1>
            <p class="text-gray-500 dark:text-gray-400 mt-1">Танзими маълумот ва ҳуқуқҳои дастрасии корбарони система.</p>
        </div>
        <a href="{% url 'user_create' %}" class="bg-blue-600 hover:bg-blue-700 text-white px-5 py-2.5 rounded-lg flex items-center gap-2 font-semibold shadow-sm transition-all active:scale-95">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path></svg>
            <span>Илова кардан</span>
        </a>
    </div>

    <div class="bg-white dark:bg-[#1a1a1a] rounded-2xl border border-gray-100 dark:border-gray-800 shadow-sm overflow-hidden transition-colors">
        <div class="p-6 border-b border-gray-50 dark:border-gray-800">
            <h2 class="text-lg font-bold text-gray-900 dark:text-white">Рӯйхати корбарон</h2>
        </div>
        <div class="overflow-x-auto">
            <table class="w-full text-left border-collapse">
                <thead>
                    <tr class="bg-gray-50 dark:bg-gray-800/50 text-[10px] uppercase tracking-widest text-gray-400 dark:text-gray-500 font-bold">
                        <th class="px-6 py-4">Корбар</th>
                        <th class="px-6 py-4">Нақш</th>
                        <th class="px-6 py-4">Ҳуқуқҳо</th>
                        <th class="px-6 py-4 text-right">Амалҳо</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-gray-50 dark:divide-gray-800 text-sm">
                    {% for u in users %}
                    <tr class="hover:bg-gray-50/50 dark:hover:bg-gray-800/30 transition-colors">
                        <td class="px-6 py-4">
                            <div class="flex items-center gap-3">
                                <div class="w-10 h-10 rounded-full bg-blue-50 dark:bg-blue-900/20 flex items-center justify-center text-blue-600 dark:text-blue-400 font-bold">
                                    {{ u.username|slice:":1"|upper }}
                                </div>
                                <div>
                                    <div class="font-bold text-gray-900 dark:text-white">{{ u.get_full_name|default:u.username }}</div>
                                    <div class="text-[10px] text-gray-400 dark:text-gray-500 font-medium">@{{ u.username }}</div>
                                </div>
                            </div>
                        </td>
                        <td class="px-6 py-4">
                            <span class="px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider {% if u.role == 'ADMIN' %}bg-purple-100 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400{% elif u.role == 'DIRECTOR' %}bg-indigo-100 text-indigo-600 dark:bg-indigo-900/30 dark:text-indigo-400{% elif u.role == 'DEPUTY' %}bg-blue-100 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400{% elif u.role == 'MANAGER' %}bg-teal-100 text-teal-600 dark:bg-teal-900/30 dark:text-teal-400{% elif u.role == 'ENGINEER' %}bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400{% else %}bg-orange-100 text-orange-600 dark:bg-orange-900/30 dark:text-orange-400{% endif %}">
                                {{ u.get_role_display }}
                            </span>
                        </td>
                        <td class="px-6 py-4">
                            <div class="flex gap-3">
                                {% if u.can_upload %}<div title="Боргузорӣ" class="w-8 h-8 rounded-lg bg-blue-500 flex items-center justify-center shadow-sm shadow-blue-500/20"><svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 14l-7 7m0 0l-7-7m7 7V3"></path></svg></div>{% endif %}
                                {% if u.can_view_all %}<div title="Дидани ҳама" class="w-8 h-8 rounded-lg bg-white border border-gray-100 dark:bg-gray-800 dark:border-gray-700 flex items-center justify-center shadow-sm"><svg class="w-5 h-5 text-gray-700 dark:text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"></path></svg></div>{% endif %}
                                {% if u.can_delete %}<div title="Нест кардан" class="w-8 h-8 rounded-lg bg-gray-100 dark:bg-gray-700 flex items-center justify-center shadow-sm"><svg class="w-5 h-5 text-gray-500 dark:text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg></div>{% endif %}
                                {% if u.can_view_registry %}<div title="Рӯйхати таҷҳизот" class="w-8 h-8 rounded-lg bg-purple-500 flex items-center justify-center shadow-sm shadow-purple-500/20"><svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"></path></svg></div>{% endif %}
                                {% if not u.can_upload and not u.can_view_all and not u.can_delete and not u.can_view_registry %}<span class="text-gray-300 dark:text-gray-600">—</span>{% endif %}
                            </div>
                        </td>
                        <td class="px-6 py-4 text-right">
                            <div class="flex items-center justify-end gap-2">
                                <a href="{% url 'user_edit' u.pk %}" class="p-2 hover:bg-blue-50 dark:hover:bg-blue-900/20 text-blue-600 dark:text-blue-400 rounded-lg transition-colors" title="Таҳрир"><svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path></svg></a>
                                {% if u.pk != user.pk %}<button type="button" class="p-2 hover:bg-red-50 dark:hover:bg-red-900/20 text-red-600 dark:text-red-400 rounded-lg transition-colors" title="Нест кардан" onclick="confirmUserDelete(event, '{% url 'user_delete' u.pk %}', '{{ u.display_name|escapejs }}')"><svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg></button>{% endif %}
                            </div>
                        </td>
                    </tr>
                    {% empty %}<tr><td colspan="4" class="px-6 py-10 text-center text-gray-500 dark:text-gray-400">Корбарон ёфт нашуданд.</td></tr>{% endfor %}
                </tbody>
            </table>
        </div>
    </div>
</div>
<script>
    function confirmUserDelete(event, url, name) {
        event.preventDefault();
        if (confirm(`Оё шумо мутмаин ҳастед, ки корбар "${name}"-ро нест кардан мехоҳед? Ин амалро баргардонида намешавад.`)) {
            const form = document.createElement('form');
            form.method = 'POST';
            form.action = url;
            const csrfInput = document.createElement('input');
            csrfInput.type = 'hidden';
            csrfInput.name = 'csrfmiddlewaretoken';
            csrfInput.value = '{{ csrf_token }}';
            form.appendChild(csrfInput);
            document.body.appendChild(form);
            form.submit();
        }
    }
</script>
{% endblock %}
"""
with open(filename, "w", encoding="utf-8") as f:
    f.write(template)
