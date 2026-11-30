<template>
  <div class="page">
    <div class="toolbar">
      <el-button type="primary" @click="openCreate">新建规则</el-button>
      <el-button @click="load">刷新</el-button>
    </div>

    <el-table v-loading="loading" :data="rules" border>
      <el-table-column prop="code" label="编码" width="110" />
      <el-table-column prop="name" label="名称" min-width="160" />
      <el-table-column label="类型" min-width="120">
        <template #default="{ row }">{{ RULE_TYPE_LABELS[row.rule_type] }}</template>
      </el-table-column>
      <el-table-column prop="severity" label="级别" width="90" />
      <el-table-column prop="expression" label="表达式" min-width="180" />
      <el-table-column prop="tolerance" label="容差" min-width="100" />
      <el-table-column label="启用" width="80">
        <template #default="{ row }">{{ row.enabled ? '是' : '否' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="140">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑规则' : '新建规则'" width="620px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="编码" required>
          <el-input v-model="form.code" :disabled="!!form.id" maxlength="32" />
        </el-form-item>
        <el-form-item label="名称" required>
          <el-input v-model="form.name" maxlength="128" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="form.rule_type" class="full">
            <el-option
              v-for="item in RULE_TYPE_OPTIONS"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="级别">
          <el-select v-model="form.severity" class="full">
            <el-option label="阻断" value="BLOCKER" />
            <el-option label="错误" value="ERROR" />
            <el-option label="警告" value="WARNING" />
          </el-select>
        </el-form-item>
        <el-form-item label="适用模板">
          <el-select v-model="form.template_id" clearable class="full">
            <el-option
              v-for="item in templates"
              :key="item.id"
              :label="`${item.code} ${item.name}`"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="数据项">
          <el-input v-model="form.item_code" maxlength="64" />
        </el-form-item>
        <el-form-item label="表达式">
          <el-input v-model="form.expression" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="容差">
          <el-input v-model="form.tolerance" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="form.enabled" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import * as api from '../../api/rule'
import { listTemplates } from '../../api/template'

const RULE_TYPE_OPTIONS = [
  { value: 'required', label: '必填' },
  { value: 'threshold', label: '阈值' },
  { value: 'balance', label: '表内平衡' },
  { value: 'cross_table', label: '跨表勾稽' },
  { value: 'enum', label: '枚举' },
  { value: 'regex', label: '正则' }
]
const RULE_TYPE_LABELS = Object.fromEntries(
  RULE_TYPE_OPTIONS.map((item) => [item.value, item.label])
)

const rules = ref([])
const templates = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const form = reactive({
  id: null,
  code: '',
  name: '',
  rule_type: 'threshold',
  severity: 'ERROR',
  template_id: null,
  item_code: '',
  expression: '',
  tolerance: '0',
  enabled: true
})

async function load() {
  loading.value = true
  try {
    const response = await api.listRules()
    rules.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

async function loadTemplates() {
  try {
    const response = await listTemplates()
    templates.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function resetForm() {
  Object.assign(form, {
    id: null,
    code: '',
    name: '',
    rule_type: 'threshold',
    severity: 'ERROR',
    template_id: null,
    item_code: '',
    expression: '',
    tolerance: '0',
    enabled: true
  })
}

function openCreate() {
  resetForm()
  dialogVisible.value = true
}

function openEdit(row) {
  Object.assign(form, {
    id: row.id,
    code: row.code,
    name: row.name,
    rule_type: row.rule_type,
    severity: row.severity,
    template_id: row.template_id,
    item_code: row.item_code,
    expression: row.expression,
    tolerance: row.tolerance,
    enabled: row.enabled
  })
  dialogVisible.value = true
}

async function save() {
  if (!form.code.trim() || !form.name.trim()) {
    ElMessage.error('编码和名称不能为空')
    return
  }
  const payload = {
    code: form.code,
    name: form.name,
    rule_type: form.rule_type,
    severity: form.severity,
    template_id: form.template_id,
    item_code: form.item_code,
    expression: form.expression,
    tolerance: form.tolerance,
    enabled: form.enabled
  }
  try {
    if (form.id) {
      await api.updateRule(form.id, payload)
    } else {
      await api.createRule(payload)
    }
    dialogVisible.value = false
    await load()
    ElMessage.success('已保存')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`删除规则 ${row.code}`, '删除确认', { type: 'warning' })
    await api.deleteRule(row.id)
    await load()
    ElMessage.success('已删除')
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error.message || '操作失败')
  }
}

onMounted(async () => {
  await Promise.all([load(), loadTemplates()])
})
</script>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.toolbar {
  display: flex;
  gap: 8px;
}

.full {
  width: 100%;
}
</style>
