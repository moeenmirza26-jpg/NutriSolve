<script setup>import {button,cn} from './index';const p=defineProps({variant:String,size:String,class:String,type:{default:'button'}})</script>
<template><button :type="type" :data-c="`Button/${variant||'default'}/${size||'default'}`" :class="cn(button({variant,size}),p.class)"><slot/></button></template>
