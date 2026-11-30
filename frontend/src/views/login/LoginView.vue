<template>
  <div class="login">
    <div class="card">
      <div class="title">金融监管报送与合规审计</div>
      <el-form :model="form" label-position="top" @submit.prevent="submit">
        <el-form-item label="用户名">
          <el-input v-model="form.username" autocomplete="username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            autocomplete="current-password"
          />
        </el-form-item>
        <el-button type="primary" class="submit" :loading="loading" @click="submit">
          登录
        </el-button>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { useUserStore } from '../../stores/user'

const router = useRouter()
const route = useRoute()
const user = useUserStore()

const form = reactive({ username: '', password: '' })
const loading = ref(false)

async function submit() {
  if (!form.username || !form.password) {
    ElMessage.error('用户名和密码不能为空')
    return
  }
  loading.value = true
  try {
    await user.login(form.username, form.password)
    const target = route.query.redirect || '/'
    await router.replace(target)
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
}

.card {
  width: 360px;
  padding: 32px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 6px;
}

.title {
  margin-bottom: 24px;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.submit {
  width: 100%;
}
</style>
