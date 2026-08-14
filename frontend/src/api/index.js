import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

// Equipment
export const getEquipment = () => api.get('/equipment')
export const createEquipment = (data) => api.post('/equipment', data)
export const updateEquipment = (data) => api.put('/equipment', data)
export const deleteEquipment = (id) => api.delete(`/equipment/${id}`)

// Process
export const getProcesses = () => api.get('/processes')
export const createProcess = (data) => api.post('/processes', data)
export const updateProcess = (data) => api.put('/processes', data)
export const deleteProcess = (id) => api.delete(`/processes/${id}`)

// Material
export const getMaterials = () => api.get('/materials')
export const createMaterial = (data) => api.post('/materials', data)
export const updateMaterial = (data) => api.put('/materials', data)
export const deleteMaterial = (id) => api.delete(`/materials/${id}`)

// Order
export const getOrders = () => api.get('/orders')
export const createOrder = (data) => api.post('/orders', data)
export const updateOrder = (data) => api.put('/orders', data)
export const deleteOrder = (id) => api.delete(`/orders/${id}`)

// Schedule
export const runSchedule = () => api.post('/schedule/run')
export const getScheduleResults = () => api.get('/schedule/results')
export const getGanttData = () => api.get('/schedule/gantt')
export const lockSchedule = (ids) => api.post('/schedule/lock', { ids })
export const unlockSchedule = (ids, confirm) => api.post('/schedule/unlock', { ids, confirm })

// Rules
export const getRules = () => api.get('/rules')
export const updateRule = (data) => api.put('/rules', data)
export const rollbackRule = (id) => api.post(`/rules/${id}/rollback`)

// Dashboard
export const getDashboardSummary = () => api.get('/dashboard/summary')
