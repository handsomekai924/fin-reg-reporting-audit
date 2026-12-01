<template>
  <div class="page">
    <div class="toolbar">
      <el-select v-model="instanceId" placeholder="报表" class="instance" @change="loadValidation">
        <el-option
          v-for="item in instances"
          :key="item.id"
          :label="`${item.id} ${item.template_code} ${item.period_value}`"
          :value="item.id"
        />
      </el-select>
      <el-button type="primary" :disabled="!instanceId" @click="runValidation">执行校验</el-button>
      <el-button @click="loadValidation">刷新</el-button>
    </div>

    <el-table :data="results" border>
      <el-table-column prop="rule_code" label="规则" width="110" />
      <el-table-column prop="rule_name" label="名称" min-width="160" />
      <el-table-column prop="severity" label="级别" width="90" />
      <el-table-column label="结果" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'PASSED' ? 'success' : 'danger'" size="small">
            {{ row.status === 'PASSED' ? '通过' : '失败' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="issue_count" label="问题数" width="80" />
      <el-table-column prop="duration_ms" label="耗时(ms)" min-width="100" />
    </el-table>

    <el-table :data="issues" border>
      <el-table-column prop="rule_code" label="规则" width="100" />
      <el-table-column prop="item_code" label="数据项" width="150" />
      <el-table-column prop="actual" label="实际值" min-width="130" />
      <el-table-column prop="expected" label="期望值" min-width="130" />
      <el-table-column prop="message" label="说明" min-width="220" />
      <el-table-column label="操作" width="130">
        <template #default="{ row }">
          <el-button link type="primary" @click="openTask(row)">生成任务</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-table :data="tasks" border>
      <el-table-column prop="id" label="任务" width="70" />
      <el-table-column label="来源" width="90">
        <template #default="{ row }">
          {{ SOURCE_LABELS[row.source] || row.source }}
        </template>
      </el-table-column>
      <el-table-column prop="issue_id" label="问题" width="70" />
      <el-table-column prop="reason" label="退回原因" min-width="180" />
      <el-table-column prop="assignee" label="负责人" min-width="120" />
      <el-table-column prop="due_date" label="期限" min-width="120" />
      <el-table-column prop="status" label="状态" width="100" />
      <el-table-column prop="resolution" label="整改说明" min-width="180" />
      <el-table-column label="操作" width="120">
        <template #default="{ row }">
          <el-button
            v-if="row.status !== 'CLOSED'"
            link
            type="primary"
            @click="closeTask(row)"
          >
            关闭
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="taskVisible" title="生成整改任务" width="420px">
      <el-form :model="taskForm" label-width="80px">
        <el-form-item label="负责人">
          <el-input v-model="taskForm.assignee" />
        </el-form-item>
        <el-form-item label="期限">
          <el-date-picker
            v-model="taskForm.due_date"
            type="date"
            value-format="YYYY-MM-DD"
            class="full"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="taskVisible = false">取消</el-button>
        <el-button type="primary" @click="saveTask">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'

import * as api from '../../api/rule'
import { listReports } from '../../api/report'

const SOURCE_LABELS = { VALIDATION: '校验', RECEIPT: '回执' }

const instances = ref([])
const instanceId = ref(null)
const results = ref([])
const issues = ref([])
const tasks = ref([])

const taskVisible = ref(false)
const taskForm = reactive({ issue_id: null, assignee: '', due_date: null })

async function loadInstances() {
  try {
    const response = await listReports()
    instances.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function loadValidation() {
  if (!instanceId.value) return
  try {
    const response = await api.getValidation(instanceId.value)
    results.value = response.data.results
    issues.value = response.data.issues
    const taskResponse = await api.listTasks()
    tasks.value = taskResponse.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function runValidation() {
  try {
    await api.validateReport(instanceId.value)
    await loadValidation()
    ElMessage.success('校验完成')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function openTask(row) {
  taskForm.issue_id = row.id
  taskForm.assignee = ''
  taskForm.due_date = null
  taskVisible.value = true
}

async function saveTask() {
  try {
    await api.createTask(taskForm.issue_id, {
      assignee: taskForm.assignee,
      due_date: taskForm.due_date
    })
    taskVisible.value = false
    await loadValidation()
    ElMessage.success('已生成')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function closeTask(row) {
  try {
    await api.updateTask(row.id, { status: 'CLOSED' })
    await loadValidation()
    ElMessage.success('已关闭')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

onMounted(loadInstances)
</script>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
}

.instance {
  width: 300px;
}

.full {
  width: 100%;
}
</style>
