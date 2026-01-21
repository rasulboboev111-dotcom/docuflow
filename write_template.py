content = r"""{% for doc in documents %}
{% url 'document_detail' doc.pk as detail_url %}
<tr class="hover:bg-gray-50/20 dark:hover:bg-gray-800/20 transition-all cursor-pointer group" onclick="window.location.href='{{ detail_url }}';">
    <td class="px-8 py-6 font-bold text-blue-600 dark:text-blue-400 text-xs transition-colors">№ {{ doc.id }}-B</td>
    <td class="px-8 py-6">
        <div>
            <p class="font-bold text-gray-900 dark:text-gray-200 text-sm transition-colors">{{ doc.title }}</p>
            <p class="text-[10px] text-gray-400 dark:text-gray-500 mt-1 uppercase tracking-tighter transition-colors">Приоритет: <span class="{% if doc.priority == 'HIGH' or doc.priority == 'URGENT' %}text-red-500 dark:text-red-400{% elif doc.priority == 'NORMAL' %}text-blue-500 dark:text-blue-400{% else %}text-gray-500{% endif %} font-bold">{{ doc.get_priority_display }}</span></p>
        </div>
    </td>
    <td class="px-8 py-6 text-gray-600 dark:text-gray-400 text-xs transition-colors">
        <div class="flex items-center gap-2">
            <div class="w-7 h-7 rounded-lg bg-gray-100 dark:bg-gray-800 flex items-center justify-center text-[9px] font-bold text-gray-400 uppercase">{{ doc.sender|slice:':2'|upper }}</div>
            <span>{{ doc.sender|default:"ТехноТаҷ" }}</span>
        </div>
    </td>
    <td class="px-8 py-6 text-gray-500 dark:text-gray-400 text-xs">{{ doc.created_at|date:"d.m.Y" }}</td>
    <td class="px-8 py-6">
        {% if doc.status == 'APPROVED' %}<span class="text-[10px] font-bold text-green-600 uppercase transition-colors">Имзо шуд</span>
        {% elif doc.status == 'REJECTED' %}<span class="text-[10px] font-bold text-red-500 uppercase transition-colors">Рад шуд</span>
        {% elif 'PENDING' in doc.status %}<span class="text-[10px] font-bold text-orange-400 uppercase">Дар назди {{ doc.get_status_display|slice:'9:'|upper }}</span>
        {% else %}<span class="text-[10px] font-bold text-blue-400 uppercase">Дар баррасӣ</span>
        {% endif %}
    </td>
    <td class="px-8 py-6 text-right">
        <div class="flex items-center justify-end gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
            <a href="{% url 'document_detail' doc.pk %}" title="Дидан" class="p-1.5 hover:bg-gray-100 rounded-lg">👁️</a>
            <a href="{{ doc.file.url }}" download title="Зеркашӣ" class="p-1.5 hover:bg-gray-100 rounded-lg">⬇️</a>
            {% if user.role == 'DIRECTOR' or user.role == 'ADMIN' or user.can_delete or user.is_superuser %}
            <button type="button" onclick="confirmDelete(event, '{% url 'delete_document' doc.pk %}', '{{ doc.title|escapejs }}');" class="p-1.5 hover:bg-red-50 text-red-500 rounded-lg">🗑️</button>
            {% endif %}
        </div>
    </td>
</tr>
{% empty %}
<tr><td colspan="6" class="px-8 py-20 text-center text-sm italic">Ягон ҳуҷҷат ёфт нашуд.</td></tr>
{% endfor %}"""
with open(r'c:\projects\docuflow\templates\documents\partials\document_table_body.html', 'w', encoding='utf-8') as f:
    f.write(content)
