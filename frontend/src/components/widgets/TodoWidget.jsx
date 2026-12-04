import React, { useState, useEffect, useCallback } from 'react';
import { ListTodo, Plus, Trash2 } from 'lucide-react';
import { executeTool, executeToolWithConfirmation } from '../../api';

const PRIORITIES = [
  { value: 'high', label: 'High', pill: 'uw-pill uw-pill-err' },
  { value: 'medium', label: 'Medium', pill: 'uw-pill uw-pill-info' },
  { value: 'low', label: 'Low', pill: 'uw-pill' },
];

/**
 * TodoWidget — daily task manager backed by the manage_task tool (SQLite).
 * Fully workable: choose a project/module scope, add tasks, tick them done,
 * delete with the exact-confirmation flow. Honest empty/error states only.
 */
export default function TodoWidget() {
  const [todos, setTodos] = useState([]);
  const [newTodoText, setNewTodoText] = useState('');
  const [project, setProject] = useState('General');
  const [module, setModule] = useState('Root');
  const [priority, setPriority] = useState('medium');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchTodos = useCallback(async () => {
    setError('');
    try {
      const data = await executeTool('manage_task', { action: 'list', project_name: project }, { sessionId: 'todo_widget' });
      if (!data.success) throw new Error(data.error || 'Task list unavailable.');
      setTodos(data.data.tasks || []);
    } catch (err) {
      setTodos([]);
      setError(err.message || 'Task list unavailable.');
    }
  }, [project]);

  useEffect(() => { fetchTodos(); }, [fetchTodos]);

  const handleAddTodo = async (event) => {
    event.preventDefault();
    if (!newTodoText.trim() || loading) return;
    setLoading(true);
    try {
      const data = await executeTool('manage_task', {
        action: 'create',
        project_name: project,
        module_name: module,
        title: newTodoText.trim(),
        priority,
        status: 'todo',
      }, { sessionId: 'todo_widget' });
      if (!data.success) throw new Error(data.error || 'Task creation failed.');
      setNewTodoText('');
      setError('');
      fetchTodos();
    } catch (err) {
      setError(err.message || 'Task creation failed.');
    } finally {
      setLoading(false);
    }
  };

  const toggleTodo = async (id, currentStatus) => {
    const nextStatus = currentStatus === 'done' ? 'todo' : 'done';
    try {
      const data = await executeTool('manage_task', { action: 'update_status', task_id: id, status: nextStatus }, { sessionId: 'todo_widget' });
      if (!data.success) throw new Error(data.error || 'Task update failed.');
      setError('');
      fetchTodos();
    } catch (err) {
      setError(err.message || 'Task update failed.');
    }
  };

  const deleteTask = async (id) => {
    try {
      const data = await executeToolWithConfirmation('manage_task', { action: 'delete', task_id: id }, 'todo_widget');
      if (!data.success) throw new Error(data.error || 'Task deletion failed.');
      setError('');
      fetchTodos();
    } catch (err) {
      setError(err.message || 'Task deletion failed.');
    }
  };

  const open = todos.filter((todo) => todo.status !== 'done');
  const done = todos.length - open.length;

  return (
    <div className="flex flex-col gap-2.5">
      <div className="uw-section" style={{ padding: '8px 10px' }}>
        <div className="uw-section-title">
          <span className="flex items-center gap-1.5"><ListTodo size={12} aria-hidden="true" /> Task backlog</span>
          <span className="uw-muted">{open.length} open{done ? ` · ${done} done` : ''}</span>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="uw-label" htmlFor="todo-project">Project scope</label>
            <input id="todo-project" className="uw-input" value={project} onChange={(e) => setProject(e.target.value)} maxLength={80} />
          </div>
          <div>
            <label className="uw-label" htmlFor="todo-module">Module</label>
            <input id="todo-module" className="uw-input" value={module} onChange={(e) => setModule(e.target.value)} maxLength={80} />
          </div>
        </div>
      </div>

      <form onSubmit={handleAddTodo} className="uw-btn-row" style={{ alignItems: 'stretch' }}>
        <input
          type="text"
          value={newTodoText}
          onChange={(e) => setNewTodoText(e.target.value)}
          placeholder="What needs doing?"
          aria-label="New task"
          className="uw-input"
          style={{ flex: 1, minWidth: 0 }}
          maxLength={200}
        />
        <select value={priority} onChange={(e) => setPriority(e.target.value)} aria-label="Priority" className="uw-select" style={{ width: 'auto' }}>
          {PRIORITIES.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
        </select>
        <button type="submit" disabled={loading || !newTodoText.trim()} className="uw-btn uw-btn-primary">
          <Plus size={12} aria-hidden="true" /> Add
        </button>
      </form>

      {error && <p className="uw-error" role="alert">Unavailable: {error}</p>}
      {loading && <p className="uw-loading">Working…</p>}

      <div className="uw-list">
        {!error && todos.length === 0 ? (
          <p className="uw-empty">No tasks in this project yet. Add the first one above.</p>
        ) : (
          todos.map((todo) => {
            const pill = PRIORITIES.find((item) => item.value === (todo.priority || 'medium')) || PRIORITIES[2];
            const isDone = todo.status === 'done';
            return (
              <div key={todo.id} className="uw-item">
                <div className="uw-check uw-item-main">
                  <input
                    type="checkbox"
                    checked={isDone}
                    onChange={() => toggleTodo(todo.id, todo.status)}
                    aria-label={`Mark ${todo.title} ${isDone ? 'not done' : 'done'}`}
                  />
                  <div style={{ minWidth: 0 }}>
                    <p className="uw-item-title" style={isDone ? { textDecoration: 'line-through', color: 'rgba(255,255,255,0.4)' } : undefined}>
                      {todo.title}
                    </p>
                    <div className="uw-btn-row" style={{ gap: 4, marginTop: 3 }}>
                      <span className={pill}>{todo.priority || 'medium'}</span>
                      {todo.due_date && <span className="uw-pill uw-pill-warn">due {String(todo.due_date).slice(0, 10)}</span>}
                      <span className="uw-meta" style={{ alignSelf: 'center' }}>{todo.module_name}</span>
                    </div>
                  </div>
                </div>
                <div className="uw-item-actions">
                  <button
                    type="button"
                    onClick={() => deleteTask(todo.id)}
                    className="uw-btn uw-btn-danger uw-btn-sm"
                    aria-label={`Delete task ${todo.title}`}
                    title="Delete task (asks for confirmation)"
                  >
                    <Trash2 size={11} aria-hidden="true" />
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
