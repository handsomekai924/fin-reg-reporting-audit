<template>
  <el-container class="layout">
    <el-aside width="200px" class="aside">
      <div class="brand">监管报送</div>
      <el-menu :default-active="route.path" router class="menu">
        <el-menu-item v-for="item in menu" :key="item.path" :index="item.path">
          {{ item.title }}
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <span class="page-title">{{ route.meta.title }}</span>
        <div class="role">
          <span class="role-label">角色</span>
          <el-select :model-value="user.role" size="small" class="role-select" @change="onRoleChange">
            <el-option v-for="item in ROLES" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </div>
      </el-header>

      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ROLES, useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const user = useUserStore()

const menu = computed(() => {
  const layout = router.options.routes.find((item) => item.path === '/')
  return (layout?.children || [])
    .filter((item) => item.meta?.title && (item.meta.roles || []).includes(user.role))
    .map((item) => ({ path: `/${item.path}`, title: item.meta.title }))
})

onMounted(() => {
  if (route.path === '/' && menu.value.length) {
    router.replace(menu.value[0].path)
  }
})

function onRoleChange(role) {
  user.setRole(role)
  const roles = route.meta.roles || []
  if (roles.length && !roles.includes(role)) {
    router.replace({ name: 'forbidden' })
  }
}
</script>

<style scoped>
.layout {
  height: 100vh;
}

.aside {
  border-right: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
}

.brand {
  height: 56px;
  display: flex;
  align-items: center;
  padding: 0 20px;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  border-bottom: 1px solid #ebeef5;
}

.menu {
  border-right: none;
  flex: 1;
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #ebeef5;
  background: #fff;
}

.page-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.role {
  display: flex;
  align-items: center;
  gap: 8px;
}

.role-label {
  font-size: 13px;
  color: #606266;
}

.role-select {
  width: 110px;
}

.main {
  background: #f5f7fa;
}
</style>
